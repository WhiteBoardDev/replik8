from tracker.registry import torrent_registry
from tracker.TorrentFile import TorrentFile

def test_valid_torrents_pass_info_check():
    for torrent in [
            "tests/tracker/hello.torrent",
            # TODO: these should pass, but the parser fails on them
            #"tests/tracker/single_file_bep_v2.torrent",
            #"tests/tracker/multi_files_bep_v2.torrent",
            ]:
        with open(torrent, "rb") as tfile:
            t = TorrentFile("test.torrent", tfile.readline())
            assert(torrent_registry._check_info_for_errors(t) == None)
