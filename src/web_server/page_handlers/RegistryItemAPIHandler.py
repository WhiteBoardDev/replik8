from web_server.page_handlers.json_request_parser import parse_json_request
from tracker.TorrentFile import TorrentFile
import base64
import json
from web_server.page_handlers.StatusCodeOnlyHandler import StatusCodeOnlyHandler
from pydantic import BaseModel
from tracker.registry.internal.torrent_download import bencode_torrent_for_user
import tracker.registry.torrent_registry as torrent_registry
from tracker.registry.user_management.users import get_user_by_id
import shared_utils.app_logging
from tracker.InvalidUserInputError import InvalidUserInputError
from typing import override
from web_server.page_handlers.PageHandlerAbs import (
    PageHandlerAbs,
    RequestAttrs,
    ResponseFuncs,
    RoutingConfig,
    MatchType,
)
import tracker.registry.torrent_registry as reg


def _get_info_hash(req: RequestAttrs):
    return req.query_params["info_hash"][0]


_logger = shared_utils.app_logging.get_logger("RegistryItemDownloadHandler")


class AddTorrentRequest(BaseModel):
    torrent_file_name: str
    torrent_base64: str
    description: str
    path: str


invalid_req = StatusCodeOnlyHandler(400)
unauthenticated = StatusCodeOnlyHandler(401)


class RegistryItemAPIHandler(PageHandlerAbs):
    def __init__(self, announce_url: str, server_id: str) -> None:
        super().__init__()
        assert isinstance(announce_url, str)
        assert len(announce_url) > 0
        self.server_id = server_id
        self._annouce_url = announce_url

    @override
    def get_routing_config(self) -> RoutingConfig:
        return RoutingConfig(path="/api/torrent", match_type=MatchType.EXACT)

    @override
    def handle_get(self, req: RequestAttrs, res: ResponseFuncs) -> None:
        info_hash_hex = _get_info_hash(req)
        info_hash = bytes.fromhex(info_hash_hex)

        assert req.authenticated_user_id is not None, (
            "Internal error - this endpoint should be protected by auth"
        )

        bencoded = bencode_torrent_for_user(
            req.authenticated_user_id, info_hash, f"{self._annouce_url}/api/announce"
        )
        if isinstance(bencoded, InvalidUserInputError):
            _logger.warning(bencoded.message)
            res.send_response(400)
            res.end_headers()
            res.wfile.write(b"Bad user input")
        else:
            res.send_response(200)
            res.send_header("Content-Length", str(len(bencoded[1])))
            res.send_header(
                "Content-Disposition", f"attachment; filename={bencoded[0]}"
            )
            res.send_header("Content-Type", "application/x-bittorrent")
            res.end_headers()
            res.wfile.write(bencoded[1])

    @override
    def handle_post(self, req: RequestAttrs, res: ResponseFuncs) -> None:
        if req.authenticated_user_id is None:
            unauthenticated.handle_get(req, res)
            return
        try:
            add_torrent_req = parse_json_request(req, AddTorrentRequest)
            if isinstance(add_torrent_req, InvalidUserInputError):
                res.send_response(400)
                res.end_headers()
                res.wfile.write(json.dumps({"error": add_torrent_req.message}).encode())
                return
        except:
            invalid_req.handle_get(req, res)
            return

        torrent_file = TorrentFile(
            file_name=add_torrent_req.torrent_file_name,
            file_contents=base64.b64decode(add_torrent_req.torrent_base64),
        )

        add_result = torrent_registry.add_new_item(
            torrent_file=torrent_file,
            user_id=req.authenticated_user_id,
            description=add_torrent_req.description,
            path=add_torrent_req.path,
            server_id=self.server_id,
        )

        if isinstance(add_result, InvalidUserInputError):
            res.send_response(400)
            res.end_headers()
            res.wfile.write(json.dumps({"error": add_result.message}).encode())
            return

        res.send_header("Location", f"{self.get_routing_config().path}?info_hash={add_result.hex()}")
        res.send_response(200)
        res.end_headers()
