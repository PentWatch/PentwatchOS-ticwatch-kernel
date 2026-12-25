#!/usr/bin/env python3
"""Build a flashable boot.img for the TicWatch Pro 3 Ultra GPS (rubyfish).

Usage: python3 scripts/make_boot_img.py zImage-dtb boot.img

The header values are the ones used by the stock PMRB.210831.003 boot.img.
The stock image has no ramdisk because the system partition is the root.
"""
import hashlib
import struct
import sys

PAGE_SIZE = 2048
PARTITION_SIZE = 32 * 1024 * 1024
HEADER_VERSION = 1
HEADER_SIZE = 1648
KERNEL_ADDR = 0x80008000
RAMDISK_ADDR = 0x81000000
SECOND_ADDR = 0x80F00000
TAGS_ADDR = 0x80000100
OS_VERSION = 0x12000155  # Android 9, security patch 2021-05
CMDLINE = (
    "console=null androidboot.console=null androidboot.hardware=rubyfish "
    "user_debug=30 msm_rtb.filter=0x237 ehci-hcd.park=3 "
    "androidboot.bootdevice=7824900.sdhci lpm_levels.sleep_disabled=1 "
    "earlycon=msm_hsl_uart,0x78B0000 vmalloc=300M "
    "firmware_class.path=/vendor/firmware_mnt/image "
    "androidboot.usbconfigfs=true loop.max_part=7 buildvariant=user"
)

ZIMAGE_MAGIC = 0x016F2818
FDT_MAGIC = 0xD00DFEED


def check_kernel(kernel):
    """Refuse kernels the bootloader could not start."""
    if len(kernel) < 0x30:
        sys.exit("ERROR: kernel file is too small")
    magic, start, end = struct.unpack_from("<3I", kernel, 0x24)
    if magic != ZIMAGE_MAGIC:
        sys.exit("ERROR: kernel is not an ARM zImage")
    pos = end - start
    count = 0
    while pos + 8 <= len(kernel):
        fdt_magic, size = struct.unpack_from(">2I", kernel, pos)
        if fdt_magic != FDT_MAGIC:
            break
        if b"__symbols__" not in kernel[pos:pos + size]:
            sys.exit("ERROR: dtb %d has no __symbols__, dtbo cannot apply" % count)
        pos += size
        count += 1
    if not count or pos != len(kernel):
        sys.exit("ERROR: appended dtbs are missing or damaged")
    print("kernel: %d bytes, %d dtbs with symbols" % (len(kernel), count))


def build(kernel):
    # Image id: SHA-1 over kernel, ramdisk, second and recovery dtbo.
    digest = hashlib.sha1()
    for part in (kernel, b"", b"", b""):
        digest.update(part)
        digest.update(struct.pack("<I", len(part)))

    header = struct.pack(
        "<8s10I16s512s32s1024sIQI",
        b"ANDROID!",
        len(kernel), KERNEL_ADDR,
        0, RAMDISK_ADDR,
        0, SECOND_ADDR,
        TAGS_ADDR, PAGE_SIZE, HEADER_VERSION, OS_VERSION,
        b"", CMDLINE.encode("ascii"), digest.digest(), b"",
        0, 0, HEADER_SIZE,
    )
    image = header.ljust(PAGE_SIZE, b"\0") + kernel
    return image + b"\0" * (-len(image) % PAGE_SIZE)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], "rb") as f:
        kernel = f.read()
    check_kernel(kernel)
    image = build(kernel)
    if len(image) > PARTITION_SIZE:
        sys.exit("ERROR: image does not fit in the boot partition")
    with open(sys.argv[2], "wb") as f:
        f.write(image)
    print("OK: wrote %s (%d bytes)" % (sys.argv[2], len(image)))


if __name__ == "__main__":
    main()
