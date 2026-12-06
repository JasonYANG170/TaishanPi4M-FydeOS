from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import argparse
import struct
import subprocess

parser = argparse.ArgumentParser(description="Prepare a Taishan Pi 4M boot script for the Rock 5 FydeOS disk")
parser.add_argument("--vendor-script", type=Path, required=True)
parser.add_argument("--board-dtb", type=Path, required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
original = args.vendor_script.read_bytes()
length = struct.unpack_from(">I", original, 64)[0]
assert original[:4] == bytes.fromhex("27051956") and len(original) >= length + 72
script = original[72:72 + length].decode().rstrip("\0")
target = "rk3588-lckfb-tspi-4m.dtb"
stock = 'load ${devtype} ${devnum}:${rootpart} ${fdt_addr_r} ${prefix}${fdtfile}'
assert script.count(stock) == 2
new = ('load ${devtype} ${devnum}:${distro_bootpart} ${fdt_addr_r} '
       '${prefix}rockchip/rk3588-lckfb-tspi-4m.dtb || exit')
script = script.replace(stock, new)
script = script.replace('echo "fdtfile: ${prefix}${fdtfile}"',
                        'echo "fdtfile: Taishan Pi 4M"')
args.output.mkdir(parents=True, exist_ok=True)
(args.output / "rockchip").mkdir(exist_ok=True)
copyfile(args.board_dtb, args.output / "rockchip" / target)
with TemporaryDirectory() as directory:
    path = Path(directory) / "boot.cmd"
    path.write_text(script)
    subprocess.run(["mkimage", "-A", "arm", "-T", "script", "-C", "none",
                    "-n", "Taishan Pi 4M", "-d", path, args.output / "boot.scr.uimg"], check=True)
