from typing import Sequence
from tracker.bencoder import Bencoder
from tracker.InvalidUserInputError import InvalidUserInputError
from tracker.registry.validation import FieldValidatorBuilder
from .internal.registry_data_access import *
from .RegistryItem import RegistryItem
from tracker.registry.registry_navigation import refresh_nagivation_tree
from tracker.TorrentFile import TorrentFile

_logger = get_logger("torrent_registry")

_path_validator = (
    FieldValidatorBuilder("path")
    .matches_regex(
        r"^(?:/[a-zA-Z0-9 _]+){0,10}$",
        "Path must only contain alpha characters and spaces",
    )
    .build()
)
_name_validator = FieldValidatorBuilder("name").length(1, 100).build()
_description_validator = FieldValidatorBuilder("description").length(1, 5000).build()


def _reduce_errors(
    possible_errors: Sequence[None | InvalidUserInputError],
) -> None | InvalidUserInputError:
    possible = [x for x in possible_errors if isinstance(x, InvalidUserInputError)]
    if len(possible) > 0:
        return possible[0]


# TODO: should this per part of the TorrentFile constructor?  Why create an
# invalid TorrentFile in the first place?  Why not stop it there, early?
def _check_info_for_errors(torrent_file: TorrentFile) -> str | None:
    """
    Checks a given torrent file if it contains valid structure to be accepted by
    this tracker. Returns a string describing the error or None if it is accepted.
    Short circuits upon the first error encountered.
    """
    SHA1_HASH_LEN_BYTES = 20
    req_info_keys = {b"name", b"piece length", b"pieces"}
    xor_info_keys = {b"length", b"files"}
    req_files_keys = {b"length", b"path"}

    info = torrent_file.get_info()

    missing_keys = req_info_keys - info.keys()
    if missing_keys:
        return f"missing required keys: {missing_keys}"

    pieces_len = len(info[b"pieces"])
    if (pieces_len % SHA1_HASH_LEN_BYTES) != 0:
        return f"pieces must be a multiple of 20 (got {pieces_len})"

    present_xor_keys = xor_info_keys & info.keys()
    if len(present_xor_keys) != 1:
        return f"must include one of {xor_info_keys}, but not both"

    if b"files" in info:
        if not isinstance(info[b"files"], list):
            return "info 'files' must be a list"

        for file in info[b"files"]:
            if not isinstance(file, dict):
                return "elements of info 'files' list must be dicts"
            if not req_files_keys.issubset(file.keys()):
                return f"file must contain {req_files_keys}"

    return None


def _add_key_if_present(key: bytes, src: dict, dest: dict):
    if key in src:
        dest[key.decode()] = src[key]


def _copy_and_customize_info_dict(info_dict_original: dict, server_id: str) -> dict:
    """
    Ensures the file is globally unique by adding a random value to the info dict.
    Only copies specific values from the original info hash to avoid extra fluff and
    sanitize input.
    """

    updated_info_dict = {
        "private": 1,
        "sid": server_id,
        "name": info_dict_original[b"name"],
        "piece length": info_dict_original[b"piece length"],
        "pieces": info_dict_original[b"pieces"],
    }

    _add_key_if_present(b"length", info_dict_original, updated_info_dict)
    _add_key_if_present(b"files", info_dict_original, updated_info_dict)
    _add_key_if_present(b"file tree", info_dict_original, updated_info_dict)
    _add_key_if_present(b"meta version", info_dict_original, updated_info_dict)

    return updated_info_dict


def _copy_and_customize_torrent(original: TorrentFile, server_id: str) -> TorrentFile:
    updated_info = _copy_and_customize_info_dict(original.get_info(), server_id)
    updated_torrent_bytes = Bencoder().withDict({"info": updated_info}).asBytes()
    updated_torrent = TorrentFile(original.file_name, updated_torrent_bytes)
    return updated_torrent


def update_existing_item(
    info_hash_v1: bytes, name: str, description: str, path: str
) -> None | InvalidUserInputError:
    validation_error = _reduce_errors(
        [
            _path_validator(path),
            _name_validator(name),
            _description_validator(description),
        ]
    )
    if validation_error is not None:
        return validation_error

    update_values(info_hash_v1, name, description, path)
    refresh_nagivation_tree()


def add_new_item(
    torrent_file: TorrentFile, user_id: str, description: str, path: str, server_id: str
) -> InvalidUserInputError | bytes:
    """
    Adds a new file to the registry. returns info_hash_v1 of newly item added
    """
    info_errors = _check_info_for_errors(torrent_file)

    if info_errors is not None:
        return InvalidUserInputError(info_errors)

    updated_torrent = _copy_and_customize_torrent(torrent_file, server_id)
    validation_error = _reduce_errors(
        [
            _path_validator(path),
            _name_validator(torrent_file.file_name),
            _description_validator(description),
        ]
    )
    if validation_error is not None:
        return validation_error

    info_hash_v1 = updated_torrent.compute_info_hash_v1()

    registry_item = RegistryItem(
        name=updated_torrent.file_name.removesuffix(".torrent"),
        path=path,
        info_hash_v1=info_hash_v1,
        info_hash_v2=updated_torrent.compute_info_hash_v2(),
        info_bytes=Bencoder().withDict(updated_torrent.get_info()).asBytes(),
        owner_user_id=user_id,
        description=description,
        total_size=updated_torrent.total_size,
        files=[
            RegistryItemFile(path=file[0], length=file[1])
            for file in updated_torrent.files
        ],
    )

    insert_resp = insert_registry_item(registry_item)
    if isinstance(insert_resp, InvalidUserInputError):
        return insert_resp
    refresh_nagivation_tree()
    _logger.info(f"Created new registry item {info_hash_v1}")
    return info_hash_v1


def delete_item(
    authenticated_user_id: str, info_hash: bytes
) -> InvalidUserInputError | None:

    registry_item = get_by_info_hash(info_hash)
    if isinstance(registry_item, InvalidUserInputError):
        return registry_item

    if registry_item.owner_user_id != authenticated_user_id:
        return InvalidUserInputError("Unauthorized to delete registry item")

    delete_registry_item(registry_item.info_hash_v1)
    refresh_nagivation_tree()
    # TODO delete peer history?


def get_item_by_info_hash(info_hash: bytes) -> RegistryItem | InvalidUserInputError:
    return get_by_info_hash(info_hash)
