### AnyKernel3 Ramdisk Mod Script
## osm0sis @ xda-developers
## Configured for OnePlus Ace 3 Pro (corvette) - LineageOS 23.2

### AnyKernel setup
properties() { '
kernel.string=LineageOS 23.2 + KernelSU-Next + SUSFS for OnePlus Ace 3 Pro (corvette)
do.devicecheck=0
do.modules=0
do.systemless=1
do.cleanup=1
do.cleanuponabort=0
device.name1=corvette
device.name2=OP5D06L1
device.name3=PJX110
supported.versions=15-16
supported.patchlevels=
supported.vendorpatchlevels=
'; } # end properties

### AnyKernel install
block=boot;
is_slot_device=1;
ramdisk_compression=auto;
patch_vbmeta_flag=auto;

# import functions/variables and setup patching - see for reference (DO NOT REMOVE)
. tools/ak3-core.sh;

# dump boot and unpack (kernel-only boot.img header v4)
split_boot;

# write new boot image with updated kernel Image
flash_boot;
## end boot install
