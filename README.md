# TaishanPi4M-FydeOS

立创泰山派 4M 的 FydeOS 23.1 启动与图形适配。使用 ROCK 5B 的 FydeOS 底包，搭配 4M 的 U-Boot、设备树和 Panthor 覆盖层。

## 设备信息

| 项目 | 配置 |
| --- | --- |
| 开发板 | 立创泰山派 4M，Rockchip RK3588 |
| 系统 | FydeOS for SBC 23.1，ARM64 |
| 内核 | FydeOS Linux `6.1.75` |
| 引导 | 4M U-Boot `v2026.10`，从 EFI 分区加载 `rk3588-lckfb-tspi-4m.dtb` |
| 图形 | Mali-G610，使用 FydeOS 内置 Panthor 和 Rockchip DRM |

## 本地构建

在 Linux 或 WSL Ubuntu 中准备 Python 3、`sfdisk`、`mtools`、`device-tree-compiler` 和 `u-boot-tools`。准备未修改的 ROCK 5B raw 底包、4M 的 `u-boot-rockchip.bin` 和适用于 FydeOS 6.1 内核的 4M DTB。DTB 的板级兼容名为 `lckfb,tspi-4m-rk3588`。

```bash
python3 tools/prepare-image.py --image fydeos-rock5b.raw \
  --loader u-boot-rockchip.bin --board-dtb rk3588-lckfb-tspi-4m.dtb \
  --output out/fydeos-taishanpi-4m.img
```

构建会将 4M 引导程序写入新镜像的 `RWFW` 分区，更新 EFI 分区中的启动脚本和 DTB。Panthor 覆盖层保留 4M 原有 GPU 供电和散热引用。 [设备树覆盖层](device/rk3588-lckfb-tspi-4m-panthor.dtso)

## 烧录

`out/fydeos-taishanpi-4m.img` 是整盘 raw 镜像。使用支持整盘镜像的工具从目标介质起始地址写入。写入 eMMC 会覆盖该盘原有分区和数据。

## 实机状态

修复版已从 eMMC 启动。串口确认 Panthor 注册 Mali-G610、HDMI 显示器已连接、Chrome 发出 `LoginPromptVisible`，且 `ui` 服务在观察期间持续运行。显示器上的实际画面仍待现场确认。

## 源码来源

FydeOS 底包和 4M 引导文件由构建者准备。 [FydeOS ROCK 5B 23.1](https://fydeos.io/release/rock5b-fydeos/23.1/) · [泰山派 4M U-Boot 适配](https://github.com/ophub/u-boot/pull/65)
