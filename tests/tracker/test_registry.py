from pathlib import Path
from tracker.registry import torrent_registry
from tracker.TorrentFile import TorrentFile

def test_valid_torrents_pass_info_check():
    for torrent in [
            "tests/tracker/hello.torrent",
            "tests/tracker/single_file_bep_v2.torrent",
            "tests/tracker/multi_files_bep_v2.torrent",
            ]:
            file_contents= Path(torrent).read_bytes()
            t = TorrentFile("test.torrent", file_contents)
            assert(torrent_registry._check_info_for_errors(t) == None)
