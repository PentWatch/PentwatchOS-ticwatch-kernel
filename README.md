# TicWatch Pro 3 kernel (rover / rubyfish) - Pentwatch

Linux 4.9.232, Qualcomm SDM429w (Snapdragon Wear 4100), 32-bit ARM.

## Build

- Defconfig: `arch/arm/configs/rover_defconfig`
- Toolchain: `gcc-9-arm-linux-gnueabihf` (Ubuntu 24.04 package)
- Device trees: `arch/arm64/boot/dts/qcom/rover.dts`, `rubyfish.dts` (built from `arch/arm`)
- Output: `arch/arm/boot/zImage-dtb` (zImage with both dtbs appended)

```
make O=out ARCH=arm rover_defconfig
make -j$(nproc) O=out ARCH=arm CROSS_COMPILE=arm-linux-gnueabihf- \
  CC=arm-linux-gnueabihf-gcc-9 HOSTCFLAGS=-fcommon CONFIG_NO_ERROR_ON_MISMATCH=y
```

Add `DTC_EXT=/usr/bin/dtc` (package `device-tree-compiler`): the in-tree dtc
cannot emit the `__symbols__` node that the stock dtbo needs.

GitHub Actions: `.github/workflows/kernel.yaml` builds the kernel and publishes
a single flashable `pentwatch-boot-rubyfish-*.img` in Releases. Dtbs, config and
modules are kept in the run artifacts.

To build the image by hand:

```
python3 scripts/make_boot_img.py out/arch/arm/boot/zImage-dtb boot.img
```

## Install

Only for the TicWatch Pro 3 Ultra GPS (`rubyfish`) with an unlocked bootloader.
Keep a copy of the stock `boot.img` to go back.

```
fastboot flash boot pentwatch-boot-rubyfish-*.img
fastboot reboot
```

## Local changes vs. upstream source

- `drivers/bluetooth/hci_uart.h`: H4 declarations no longer guarded by
  `CONFIG_BT_HCIUART_H4` (hci_h4.o is always built by the Makefile).
- `arch/arm/mm/*.S`: `#alloc` / `#execinstr` section flags replaced with
  `"a"` / `"ax"` for binutils >= 2.40.
