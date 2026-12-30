
"""Build the standalone mobile medicine plugin from the owner's dumps."""
import argparse
import os
from pathlib import Path

import subprocess
import sys

PROJECT = Path(__file__).resolve().parent
SOURCE = PROJECT / "src"
LINK = PROJECT / "link"
sys.path.insert(0, str(PROJECT / "tools"))
from nro import convert


def build(output, sunbreak_romfs, use_generated_pose=False):
    compiler = os.environ.get("ARM_CC") or PROJECT.parents[1] / "02_toolchain/arm-none-eabi-gcc/bin/arm-none-eabi-gcc.exe"

    output.mkdir(parents=True, exist_ok=True)
    pose_header = output / "medicine_pose_data.h"
    if use_generated_pose:
        cached = PROJECT / "build" / "medicine_pose_data.h"
        if not cached.is_file():
            raise FileNotFoundError(f"generated pose header not found: {cached}")
        if cached.resolve() != pose_header.resolve():
            pose_header.write_bytes(cached.read_bytes())
    else:
        from build_medicine_pose import write_medicine_pose
        write_medicine_pose(pose_header, sunbreak_romfs)
    elf = output / "sunbreak_items.elf"
    subprocess.run([
        str(compiler), "-std=c11", "-mcpu=cortex-a57", "-marm", "-mfpu=neon", "-mfloat-abi=softfp",
        "-O2", "-fPIC", "-ffreestanding", "-fno-builtin", "-fno-stack-protector",
        "-fno-unwind-tables", "-fno-asynchronous-unwind-tables", "-fvisibility=hidden",
        "-nostdlib", "-shared", "-Wall", "-Wextra", "-Werror", "-Wno-unused-function",
        "-I", str(output), "-I", str(SOURCE),
        str(SOURCE / "mobile_medicine.c"), str(LINK / "nro_start.S"),
        "-Wl,-T," + str(LINK / "nro.ld"), "-Wl,--hash-style=both",
        "-Wl,--version-script=" + str(LINK / "exports.map"),
        "-Wl,--build-id=none", "-Wl,-z,noexecstack", "-Wl,-init,init,-fini,fini",
        "-o", str(elf),
    ], check=True)
    plugin = PROJECT.parents[1] / "04_build/MobileItems/0.3.7/曙光风格道具/romfs/nativeNX/plugins/sunbreak_items.nro"
    plugin.parent.mkdir(parents=True, exist_ok=True)
    plugin.write_bytes(convert(elf.read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sunbreak-romfs", type=Path, default=PROJECT.parents[1] / "Rise-Sunbreak/RomFS")
    parser.add_argument("--output", type=Path, default=PROJECT / "build")
    parser.add_argument("--use-generated-pose", action="store_true",
        help="reuse the checked-in medicine_pose_data.h; no game ROMFS dump required")
    args = parser.parse_args()
    build(args.output.resolve(), args.sunbreak_romfs.resolve(), args.use_generated_pose)
