import shutil
from dataclasses import dataclass
import dataclasses
import urllib.request
import os
import pathlib


_asset_destination = "generated/assets"


@dataclass
class Asset:
    name: str
    integrity_hash: str
    source_file_name: str | None = None
    source_url: str | None = None

    def local_destination(self) -> str:
        file_name = self.name.split("/")[-1]
        return f"{_asset_destination}/{file_name}"


_assets = (
    Asset(
        name="bootstrap_6.0.0-alpha.2.min.css",
        source_url="https://cdn.jsdelivr.net/npm/bootstrap@6.0.0-alpha.2/dist/css/bootstrap.min.css",
        integrity_hash="sha384-MKn5NWVBEuQXJE7TSKSgPUmMiSCmVTfCsR+VSSeQpHnoyJQZZFn/kBn+Ht5jZDPQ",
    ),
    Asset(
        name="htmx_2.0.10.min.js",
        source_url="https://cdn.jsdelivr.net/npm/htmx.org@2.0.10/dist/htmx.min.js",
        integrity_hash="sha384-H5SrcfygHmAuTDZphMHqBJLc3FhssKjG7w/CeCpFReSfwBWDTKpkzPP8c+cLsK+V",
    ),
    Asset(
        name="theme.css",
        source_file_name="theme.css",
        integrity_hash="sha384-8Z+UnX0/kuKEXjp23cwesgPnIn9J3DPvgDOBJRm6ktZ3lFUabyTZ1gIyX4LzAekP",
    ),
    Asset(
        "bootstrap_5.3.3.bundle.min.js",
        source_url="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js",
        integrity_hash="sha384-YvpcrYf0tY3lHB60NNkmXc5s9fDVZLESaAA55NDzOxhy9GkcIdslK1eN7N6jIeHz"
    )
)

pathlib.Path(_asset_destination).mkdir(parents=True, exist_ok=True)


for asset in _assets:
    if not os.path.isfile(asset.local_destination()):
        if asset.source_url is not None:
            urllib.request.urlretrieve(asset.source_url, asset.local_destination())
        elif asset.source_file_name is not None:
            shutil.copy2(f"assets/{asset.source_file_name}", asset.local_destination())
        else:
            raise Exception(
                f"asset {asset.name} must have either a source_url or source_file_name"
            )


css_assets = [x for x in _assets if x.name.endswith(".css")]
js_assets = [x for x in _assets if x.name.endswith(".js")]
all_known_asset_paths = set([x.local_destination() for x in _assets])


def main():
    print("assets synced")
