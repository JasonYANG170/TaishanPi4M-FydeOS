#!/usr/bin/env python3
"""Prepare a Taishan Pi 4M disk image from a local FydeOS ROCK 5B image."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

SECTOR_BYTES = 512


def call(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("image", "loader", "board-dtb", "output"):
        parser.add_argument(f"--{option}", type=Path, required=True)
    args = parser.parse_args()
    for path in (args.image, args.loader, args.board_dtb):
        if not path.is_file():
            parser.error(f"expected an input file: {path}")
    if args.output.exists() or args.output.is_symlink():
        parser.error("the output image must be a new regular file")

    table = json.loads(subprocess.check_output(["sfdisk", "--json", args.image]))["partitiontable"]
    if table["label"] != "gpt" or table["sectorsize"] != SECTOR_BYTES:
        parser.error("expected an unmodified ROCK 5B raw image with a 512-byte GPT layout")
    partitions = {part.get("name"): part for part in table["partitions"]}
    loader = partitions.get("RWFW")
    esp = partitions.get("EFI-SYSTEM")
    if not loader or not esp or loader["start"] != 64 or esp["start"] != 364544:
        parser.error("unexpected RWFW or EFI-SYSTEM layout for the tested FydeOS 23.1 image")
    if not 0 < args.loader.stat().st_size <= loader["size"] * SECTOR_BYTES:
        parser.error("the bootloader must fit inside the RWFW partition")

    compatible = subprocess.check_output(["fdtget", "-t", "s", args.board_dtb, "/", "compatible"], text=True)
    if "lckfb,tspi-4m-rk3588" not in compatible.split():
        parser.error("the DTB does not identify a Taishan Pi 4M")

    offset = esp["start"] * SECTOR_BYTES
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output.parent) as scratch:
        work = Path(scratch)
        boot = work / "boot"
        source_script = work / "stock-boot.scr.uimg"
        overlay = Path(__file__).resolve().parents[1] / "device/rk3588-lckfb-tspi-4m-panthor.dtso"
        dtbo = work / "panthor.dtbo"
        board_dtb = work / "tspi4m-panthor.dtb"
        call("dtc", "-@", "-I", "dts", "-O", "dtb", "-o", dtbo, overlay)
        call("fdtoverlay", "-i", args.board_dtb, "-o", board_dtb, dtbo)
        call("mcopy", "-i", f"{args.image}@@{offset}", "::/boot/boot.scr.uimg", source_script)
        call(sys.executable, Path(__file__).with_name("build-boot-script.py"),
             "--vendor-script", source_script, "--board-dtb", board_dtb, "--output", boot)

        new_image = work / "image.raw"
        call("cp", "--reflink=auto", "--sparse=always", "--", args.image, new_image)
        with new_image.open("r+b") as output:
            output.seek(loader["start"] * SECTOR_BYTES)
            output.write(args.loader.read_bytes())

        media = f"{new_image}@@{offset}"
        if subprocess.run(["mdir", "-i", media, "::/boot/rockchip"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
            call("mmd", "-i", media, "::/boot/rockchip")
        call("mcopy", "-o", "-i", media, boot / "boot.scr.uimg", "::/boot/boot.scr.uimg")
        call("mcopy", "-o", "-i", media, boot / "rockchip/rk3588-lckfb-tspi-4m.dtb", "::/boot/rockchip/")
        new_image.rename(args.output)


if __name__ == "__main__":
    main()
