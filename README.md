# OnePlus Ace 3 Pro (`corvette`) — LineageOS 23.2 KernelSU-Next + SUSFS Kernel Builder

基于官方 `LineageOS/android_kernel_oneplus_sm8650`（`lineage-23.2` 分支）自动编译内嵌 **KernelSU-Next + SUSFS** 的隐蔽 Root 内核，通过 GitHub Actions 使用与 LineageOS 23.2 完全一致的 AOSP `clang-r563880c` 工具链构建，并自动拉取官方 `boot.img` 重打包，产出即刷即用的 `boot.img` 与 `AnyKernel3.zip`。

## 核心特点

- **100% 贴近官方 LineageOS 23.2 配置**：叠加 `gki_defconfig` + `vendor/pineapple_GKI.config` + `vendor/oplus/pineapple_GKI.config`，完整保留一加 VOOC/UFCS 快充、马达等内建驱动。
- **保持官方 KMI 与版本字符串兼容**：自动对齐当前官方 `boot.img` 的精确内核提交并移除 `-dirty` 后缀，同时清理 `abi_gki_protected_exports_*`，确保 `vendor_boot` / `vendor_dlkm` / `system_dlkm` 中的 Wi-Fi、相机、触控、指纹模块无损加载。
- **纯内核态隐蔽 Root（KernelSU-Next + SUSFS）**：
  - 源码级内嵌 KernelSU-Next 与 SUSFS（`gki-android14-6.1`），不依赖 kprobe，默认开启 `SUS_PATH`、`SUS_MOUNT`、`SUS_KSTAT`、`SUS_MAP`、`SPOOF_UNAME`、`SPOOF_CMDLINE_OR_BOOTCONFIG`、`HIDE_KSU_SUSFS_SYMBOLS`、`OPEN_REDIRECT`、`PRIORITY_UID_FILTER`。
- **一键跟进 LineageOS 周更**：每次 LineageOS 23.2 发布新版本后，在 Actions 页面手动触发 `Build LineageOS 23.2 Kernel` 即可自动匹配最新官方 `boot.img` 编译并发布 Release。

## 刷入方法

> ⚠️ 刷入前请确认手机当前已刷入对应日期的官方 LineageOS 23.2（`corvette`），并保留官方 `boot.img` 以便随时恢复。

### 方式一：Fastboot 单刷 `boot.img`（推荐）

```bash
adb reboot bootloader
fastboot flash boot corvette-lineage23.2-*-ksunext-susfs-boot.img
fastboot reboot
```

### 方式二：Kernel Flasher / Recovery 刷入 `AnyKernel3.zip`

直接刷入 Release 中的 `*-AnyKernel3.zip` 并重启。

### 后续配置

1. 安装官方 **KernelSU-Next Manager** APK（[Releases](https://github.com/KernelSU-Next/KernelSU-Next/releases)）。
2. 如需自定义 SUSFS 隐藏规则（如伪装 bootconfig/uname、隐藏特定路径/挂载），可在 KernelSU-Next Manager 的模块页刷入 Release 附带的 `ksu_module_susfs-*.zip`（或配合社区 SUSFS WebUI 模块使用）。

### 安全回退

如果遇到任何异常，重启到 Fastboot 刷回对应版本的官方 LineageOS `boot.img` 即可秒恢复：

```bash
fastboot flash boot boot.img
fastboot reboot
```
