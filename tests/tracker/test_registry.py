from pathlib import Path
from tracker.registry import torrent_registry
from tracker.TorrentFile import TorrentFile


def _load_file(path: str) -> TorrentFile:
    file_contents= Path(path).read_bytes()
    return TorrentFile("test.torrent", file_contents)


def test_valid_torrents_pass_info_check():
    for torrent in [
            "tests/tracker/hello.torrent",
            "tests/tracker/single_file_bep_v2.torrent",
            "tests/tracker/multi_files_bep_v2.torrent",
            ]:
            assert(torrent_registry._check_info_for_errors(_load_file(torrent)) == None)



def test_invalid_torrents_fail_info_check():
    assert(torrent_registry._check_info_for_errors(_load_file("tests/tracker/hello_invalid_info_missing_name.torrent")) == "missing required keys: {b'name'}")