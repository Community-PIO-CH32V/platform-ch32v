#!/usr/bin/env python3
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple
from pathlib import Path
import json

@dataclass
class WCHChipSeries:
    name: str # e.g. QingKe V4B
    arch: str # e.g. rv32imacxw
    abi: str # e.g. ilp32
    svd_file: str # e.g. CH32V20xxx.svd
    spl_series: str
    supported_frameworks: List[str] # assumed support for **every** chip in the series.
    # has a single-precision FPU: the startup code of its SDK sets mstatus.FS.
    # Boards get build.fpu, the hard-float -march/-mabi pair for
    # board_build.floating_point = softfp (its march) and hard (both).
    fpu: bool = False

# frameworks (nonos-sdk always assumed supported)
ALL_ADDITIONAL_FRAMEWORKS = ["freertos", "harmony-liteos", "rt-thread", "tencent-os", "ch32fun"]
# known chip seriess
CH32V003 = WCHChipSeries("QingKe V2A", "rv32ecxw", "ilp32e", "CH32V003xx.svd", "ch32v00x", ["ch32fun"])
CH32V00X_M007 = WCHChipSeries("QingKe V2A-M0", "rv32ec_zmmul_xw", "ilp32e", "CH32V00Xxx.svd", "ch32v00Xx", ["freertos", "ch32fun"])
CH32V103 = WCHChipSeries("QingKe V3A", "rv32imac", "ilp32", "CH32V103xx.svd", "ch32v10x", ALL_ADDITIONAL_FRAMEWORKS[:])
CH32V203 = WCHChipSeries("QingKe V4B", "rv32imacxw", "ilp32", "CH32V203xx.svd", "ch32v20x", ALL_ADDITIONAL_FRAMEWORKS[:])
CH32V205 = WCHChipSeries("QingKe V3B", "rv32imc_zba_zbb_zbc_zbs_xw", "ilp32", "CH32V205xx.svd", "ch32v205", [])
CH32V208 = WCHChipSeries("QingKe V4C", "rv32imacxw", "ilp32", "CH32V208xx.svd", "ch32v20x", ALL_ADDITIONAL_FRAMEWORKS[:])
CH32V303 = WCHChipSeries("QingKe V4F", "rv32imacxw", "ilp32", "CH32V303xx.svd", "ch32v30x", ALL_ADDITIONAL_FRAMEWORKS[:], fpu=True)
CH32V305 = WCHChipSeries("QingKe V4F", "rv32imacxw", "ilp32", "CH32V305xx.svd", "ch32v30x", ALL_ADDITIONAL_FRAMEWORKS[:], fpu=True)
CH32V307 = WCHChipSeries("QingKe V4F", "rv32imacxw", "ilp32", "CH32V307xx.svd", "ch32v30x", ALL_ADDITIONAL_FRAMEWORKS[:], fpu=True)
CH32V317 = WCHChipSeries("QingKe V4F", "rv32imacxw", "ilp32", "CH32V317xx.svd", "ch32v30x", ALL_ADDITIONAL_FRAMEWORKS[:], fpu=True)
# CH32V407 / CH32V467 (QingKe V3V core, shared "ch32v4x7" SDK series, no ch32fun; Arduino only for the
# CH32V407VET6, the one variant of the openwch core, see known_openwchcore_variants)
CH32V4X7_FRAMEWORKS = ["freertos", "harmony-liteos", "rt-thread", "tencent-os"]
# RV32IMACB_Zve64x_Zvbb and "xw" (QingKe V3 manual): vector integers of up to 64
# bits, 64-bit vector registers, no floating point (neither vector nor scalar).
# builder/main.py takes out what the toolchain or the framework cannot use.
V3V_ARCH = "rv32imac_zba_zbb_zbc_zbs_zve64x_zvl64b_zvbb_xw"
CH32V407 = WCHChipSeries("QingKe V3V", V3V_ARCH, "ilp32", "CH32V4X7.svd", "ch32v4x7", CH32V4X7_FRAMEWORKS[:])
CH32V467 = WCHChipSeries("QingKe V3V", V3V_ARCH, "ilp32", "CH32V4X7.svd", "ch32v4x7", CH32V4X7_FRAMEWORKS[:])
CH32X035 = WCHChipSeries("QingKe V4B", "rv32imacxw", "ilp32", "CH32X035xx.svd", "ch32x035", ALL_ADDITIONAL_FRAMEWORKS[:])
# CH32X315 / CH32X305 (QingKe V3F core, shared "ch32x3x5" SDK series, no ch32fun / arduino support)
# The core has the bit manipulation (B) extension; the WCH EVT projects enable it,
# which MounRiver turns into _zba_zbb_zbc_zbs. Like the EVT, no hardware float ABI.
CH32X3X5_FRAMEWORKS = ["freertos", "harmony-liteos", "rt-thread", "tencent-os"]
CH32X315 = WCHChipSeries("QingKe V3F", "rv32imac_zba_zbb_zbc_zbs_xw", "ilp32", "CH32X315xx.svd", "ch32x3x5", CH32X3X5_FRAMEWORKS[:], fpu=True)
CH32X305 = WCHChipSeries("QingKe V3F", "rv32imac_zba_zbb_zbc_zbs_xw", "ilp32", "CH32X315xx.svd", "ch32x3x5", CH32X3X5_FRAMEWORKS[:], fpu=True)
CH32L103 = WCHChipSeries("QingKe V4B", "rv32imacxw", "ilp32", "CH32L103xx.svd", "ch32l10x", ALL_ADDITIONAL_FRAMEWORKS[:])
# WCH ships FreeRTOS and RT-Thread for each core (the _V3F and _V5F boards; the plain board builds the V3F)
CH32H417 = WCHChipSeries("QingKe V3F + V5F", "rv32imac_zba_zbb_zbc_zbs_xw", "ilp32", "CH32H417xx.svd", "ch32h417", ["freertos", "rt-thread", "ch32fun"], fpu=True)
# actually CH565, CH569
CH56X = WCHChipSeries("CH56x Series", "rv32imac", "ilp32", "CH56Xxx.svd", "ch56x", ["ch32fun"])
# no actual board definition for this yet
CH564 = WCHChipSeries("CH564", "rv32imc_zba_zbb_zbc_zbs_xw", "ilp32", "CH564.svd", "ch564", [])
# actually CH571/CH573
CH57X = WCHChipSeries("CH57x Series", "rv32imac", "ilp32", "CH57Xxx.svd", "ch57x", ["ch32fun"])
CH570_CH572 = WCHChipSeries("CH570/CH572 Series", "rv32imc_zba_zbb_zbc_zbs_xw", "ilp32", "CH572.svd", "ch572", ["ch32fun"])
# actually CH582
CH58X = WCHChipSeries("CH58x Series", "rv32imac", "ilp32", "CH58Xxx.svd", "ch58x", ["freertos", "rt-thread", "harmony-liteos", "ch32fun"])
# CH581M is seperate from this mess too, ughh 
CH585_CH584 = WCHChipSeries("CH585 Series", "rv32imc_zba_zbb_zbc_zbs_xw", "ilp32", "CH585.svd", "ch585", ["freertos", "rt-thread", "harmony-liteos", "ch32fun"])
# actually CH591/CH592
CH59X = WCHChipSeries("CH59x Series", "rv32imac", "ilp32", "CH59Xxx.svd", "ch59x", ["freertos", "rt-thread", "harmony-liteos", "ch32fun"])
CH641 = WCHChipSeries("CH641 Series", "rv32ec_zmmul_xw", "ilp32e", "CH641.svd", "ch641", [])
# WCH ships FreeRTOS, LiteOS, RT-Thread and TencentOS examples for the CH643
CH643 = WCHChipSeries("CH643 Series", "rv32imacxw", "ilp32", "CH643.svd", "ch643", ["freertos", "harmony-liteos", "rt-thread", "tencent-os"])

@dataclass
class ChipInfo:
    name: str
    flash_kb: int
    sram_kb: int
    freq_mhz: int
    package: str
    chip_type: WCHChipSeries

    def get_classification_macro(self) -> Optional[str]:
        # I don't have a good answer for that except
        # copying the data from the reference manual
        # (CH32FV2x_V3xRM-1.pdf p.4)
        dev_classes = {
            "CH32F20x_D6": ["CH32F203K8", "CH32F203C6", "CH32F203C8"],
            "CH32F20x_D8": ["CH32F203CB", "CH32F203RC", "CH32F203VC", "CH32F203RB"],
            "CH32F20x_D8C": ["CH32F205RB", "CH32F207VC"],
            "CH32F20x_D8W": ["CH32F208RB", "CH32F208WB"],
            "CH32V20x_D6": ["CH32V203F6", "CH32V203G6", "CH32V203K6", "CH32V203F8", "CH32V203G8", "CH32V203K8", "CH32V203C6", "CH32V203C8"],
            "CH32V20x_D8": ["CH32V203RB"],
            "CH32V20x_D8W": ["CH32V208GB", "CH32V208CB", "CH32V208RB", "CH32V208WB"],
            "CH32V30x_D8": ["CH32V303CB", "CH32V303RB", "CH32V303RC", "CH32V303VC"],
            "CH32V30x_D8C": ["CH32V305", "CH32V307", "CH32V317"],
            "CH32V007_M007": ["CH32V007", "CH32M007"],
        }
        for dev_class, devs in dev_classes.items():
            if any([self.name.upper().startswith(chip) for chip in devs]):
                return dev_class
        # others don't have any
        return None

    def get_riscv_arch_and_abi(self) -> Tuple[str, str]:
        return self.chip_type.arch, self.chip_type.abi

    def chip_without_package(self) -> str:
        return self.name[:-2]

    def spl_series(self) -> str:
        return self.chip_type.spl_series

    def exact_series(self) -> str:
        # TODO. only noneos_sdk uses this for getting the linker script and startup file, as well as the codegen code.
        # maybe we can rationalize this away.
        if self.name.lower().startswith("ch585") or self.name.lower().startswith("ch584"):
            return "ch585"
        if self.name.lower().startswith("ch570") or self.name.lower().startswith("ch572"):
            return "ch572"
        # ch57x, ch58x, ch59x
        if self.name.lower().startswith("ch5"):
            return self.name[0:len("ch58")].upper() + "X"
        # Hack: Even ch32x033 is recognized as x035 series.
        # This simplifies folder handling for frameworks like
        # FreeRTOS.
        if self.name.lower().startswith("ch32x03"):
            return "ch32x035"
        # Hack: A ch32v317 uses the same SDK as the ch32v307.
        if self.name.lower().startswith("ch32v317"):
            return "ch32v307"
        # Hack: the whole CH32H41x family is one SDK series. The vendor ships
        # Core/ch32h417, System/ch32h417 and startup_ch32h417_v3f.S with no
        # ch32h415 or ch32h416 counterpart, so a CH32H416RDU6 that asked for
        # its own series would fail looking for a startup file that does not
        # exist.
        if self.name.lower().startswith("ch32h41"):
            return "ch32h417"
        # CH32V407/CH32V467 share the "ch32v4x7" SDK series naming.
        if self.name.lower().startswith("ch32v407") or self.name.lower().startswith("ch32v467"):
            return "ch32v4x7"
        # CH32X315/CH32X305 share the "ch32x3x5" SDK series naming.
        if self.name.lower().startswith("ch32x315") or self.name.lower().startswith("ch32x305"):
            return "ch32x3x5"
        # CH32V203CC is a CH32V205 (WCH's CH32V205 datasheet), CH32M103 a CH32L103
        # (WCH's CH32L103 datasheet; MounRiver builds it with the L103 SDK).
        if self.name.lower().startswith("ch32v203cc"):
            return "ch32v205"
        if self.name.lower().startswith("ch32m103"):
            return "ch32l103"
        return self.name[0:len("ch32vxxx")]
    
    def get_svd_file(self) -> str:
        return self.chip_type.svd_file

# Board ids we had under wrong part numbers -> WCH's real part (WCH's
# product tables and datasheet part lists). Only kept for compatibility.
OUTDATED_BOARDS: Dict[str, str] = {
    "CH32V203F6T6": "CH32V203F6P6",
    "CH32V006F4P6": "CH32V006F4U6",
    "CH32V006F8P6": "CH32V006F8P7",
    "CH32V006F8U6": "CH32V006F8U7",
    "CH32V006K8U6": "CH32V006K8U7",
    "CH32M007E8U6": "CH32M007E8U7",
}

# Memory beyond flash and RAM at their usual addresses, per SDK series. Each
# real memory gets its own keys in the board's "upload" section, next to
# offset_address / maximum_size (flash) and maximum_ram_size (RAM); the
# linker script template uses them (CH32H41x has its own linker scripts).
MEMORY_EXTRA: Dict[str, Dict[str, Any]] = {
    # CH56x: RAMX, the second RAM block that DMA buffers (.dmadata) go into
    "ch56x": {"ramx_offset_address": "0x20020000", "maximum_ramx_size": 32 * 1024},
    # CH57x: the 18K RAM block starts at 0x20003800
    "ch57x": {"ram_offset_address": "0x20003800"},
    # CH32V4x7: the first 1K of RAM is reserved for the vector stack push
    "ch32v4x7": {"ram_reserved_size": 1024},
}

chip_db: List[ChipInfo] = [
    # Flash sizes below are CodeFlash only: the CH5xx DataFlash (and the CH59x
    # bootloader) follow it in flash but cannot hold the program.
    # CH56x: 448K CodeFlash + 32K DataFlash; 16K RAMS + 32K RAMX (RAMX in MEMORY_EXTRA)
    ChipInfo("CH569W", 448, 16, 120, "QFN68", CH56X),
    ChipInfo("CH565W", 448, 16, 120, "QFN68", CH56X),
    ChipInfo("CH565M", 448, 16, 120, "QFN40", CH56X),
    # CH57x (+32K DataFlash; RAM starts at 0x20003800, see MEMORY_EXTRA)
    ChipInfo("CH573X", 448, 16+2, 20, "QFN32", CH57X),
    ChipInfo("CH573F", 448, 16+2, 20, "QFN28", CH57X),
    ChipInfo("CH573Q", 192, 16+2, 20, "LQFP32", CH57X),
    ChipInfo("CH571F", 192, 16+2, 20, "QFN28", CH57X),
    ChipInfo("CH571D", 192, 16+2, 20, "QFN20", CH57X),
    ChipInfo("CH571K", 192, 16+2, 20, "ESSOP10", CH57X),
    # CH570/CH572 (+8K DataFlash)
    ChipInfo("CH572D", 240, 12, 100, "QFN20", CH570_CH572),
    ChipInfo("CH572Q", 240, 12, 100, "DFN10X3", CH570_CH572),
    ChipInfo("CH572R", 240, 12, 100, "TSSOP16", CH570_CH572),
    ChipInfo("CH570D", 240, 12, 100, "QFN20", CH570_CH572),
    ChipInfo("CH570Q", 240, 12, 100, "DFN10X3", CH570_CH572),
    ChipInfo("CH570E", 240, 12, 100, "SOP8", CH570_CH572),
    # CH58x (+32K DataFlash)
    ChipInfo("CH583M", 448, 32, 20, "QFN48", CH58X),
    ChipInfo("CH582M", 448, 32, 20, "QFN48", CH58X),
    ChipInfo("CH582F", 448, 32, 20, "QFN28", CH58X),
    ChipInfo("CH581F", 192, 32, 20, "QFN28", CH58X),
    # CH585 and CH584 (448K CodeFlash, 32K DataFlash, 24K bootloader).
    # CH584 has 96K RAM, the CH585 128K (WCH's CH585 README).
    ChipInfo("CH585M", 448, 128, 78, "QFN48", CH585_CH584),
    ChipInfo("CH585F", 448, 128, 78, "QFN32", CH585_CH584),
    ChipInfo("CH585C", 448, 128, 78, "QFN26C3", CH585_CH584),
    ChipInfo("CH585D", 448, 128, 78, "QFN20", CH585_CH584),
    ChipInfo("CH584M", 448, 96, 78, "QFN48", CH585_CH584),
    ChipInfo("CH584F", 448, 96, 78, "QFN32", CH585_CH584),

    # CH59x (+32K DataFlash, +24K bootloader)
    ChipInfo("CH592X", 448, 24+2, 60, "QFN32", CH59X),
    ChipInfo("CH592F", 448, 24+2, 60, "QFN28", CH59X),
    ChipInfo("CH591F", 192, 24+2, 60, "QFN28", CH59X),
    ChipInfo("CH591D", 192, 24+2, 60, "QFN20", CH59X),
    ChipInfo("CH591R", 192, 24+2, 60, "TSSOP16", CH59X),
    # CH641
    ChipInfo("CH641F", 16, 2, 48, "QFN28", CH641),
    ChipInfo("CH641D", 16, 2, 48, "QFN20", CH641),
    ChipInfo("CH641X", 16, 2, 48, "QFN20", CH641),
    ChipInfo("CH641P", 16, 2, 48, "QFN16", CH641),
    # CH643
    ChipInfo("CH643W", 62, 20, 48, "QFN80", CH643),
    ChipInfo("CH643Q", 62, 20, 48, "LQFP64", CH643),
    ChipInfo("CH643L", 62, 20, 48, "LQFP48", CH643),
    ChipInfo("CH643U", 62, 20, 48, "QSOP28", CH643),
    # "CH32V00X" actually V002, V004, V005, V006, V007
    ChipInfo("CH32V002J4M6", 16, 4, 48, "SOP8", CH32V00X_M007),
    ChipInfo("CH32V002D4U6", 16, 4, 48, "QFN12", CH32V00X_M007),
    ChipInfo("CH32V002A4M6", 16, 4, 48, "SOP16", CH32V00X_M007),
    ChipInfo("CH32V002F4U6", 16, 4, 48, "QFN20", CH32V00X_M007),
    ChipInfo("CH32V002F4P6", 16, 4, 48, "TSSOP20", CH32V00X_M007),
    # CH32V003
    ChipInfo("CH32V003F4P6", 16, 2, 48, "TSSOP20", CH32V003),
    ChipInfo("CH32V003F4U6", 16, 2, 48, "QFN20", CH32V003),
    ChipInfo("CH32V003A4M6", 16, 2, 48, "SOP16", CH32V003),
    ChipInfo("CH32V003J4M6", 16, 2, 48, "SOP8", CH32V003),
    # CH32V004
    ChipInfo("CH32V004F6P1", 32, 6, 48, "TSSOP20", CH32V00X_M007),
    ChipInfo("CH32V004F6U1", 32, 6, 48, "QFN20", CH32V00X_M007),
    # CH32V005
    ChipInfo("CH32V005D6U6", 32, 6, 48, "QFN12", CH32V00X_M007),
    ChipInfo("CH32V005F6P6", 32, 6, 48, "TSSOP20", CH32V00X_M007),
    ChipInfo("CH32V005F6U6", 32, 6, 48, "QFN20", CH32V00X_M007),
    ChipInfo("CH32V005E6R6", 32, 6, 48, "QSOP24", CH32V00X_M007),
    # CH32V006
    ChipInfo("CH32V006F8P7", 62, 8, 48, "TSSOP20", CH32V00X_M007),
    ChipInfo("CH32V006F8U7", 62, 8, 48, "QFN20", CH32V00X_M007),
    ChipInfo("CH32V006F4U6", 16, 4, 48, "QFN20", CH32V00X_M007),
    ChipInfo("CH32V006E8R6", 62, 8, 48, "QSOP24", CH32V00X_M007),
    ChipInfo("CH32V006E8R7", 62, 8, 48, "QSOP24", CH32V00X_M007),
    ChipInfo("CH32V006D8U7", 62, 8, 48, "QFN12", CH32V00X_M007),
    ChipInfo("CH32V006K8U7", 62, 8, 48, "QFN32", CH32V00X_M007),
    # CH32V007
    ChipInfo("CH32V007E8R6", 62, 8, 48, "QSOP24", CH32V00X_M007),
    ChipInfo("CH32V007E8R7", 62, 8, 48, "QSOP24", CH32V00X_M007),
    ChipInfo("CH32V007K8U6", 62, 8, 48, "QFN32", CH32V00X_M007),
    ChipInfo("CH32V007K8U7", 62, 8, 48, "QFN32", CH32V00X_M007),
    # CH32M007: 62K code flash like the CH32V007 (CH32V007DS0 table 1-1). WCH's
    # product page says 65K: that adds the 3328-byte BOOT area, which
    # WCH-LinkUtility can turn into user flash (datasheet 1.4.2, the V007 too).
    # It lies at 0x1FFF0000, not behind the 62K, so a firmware linked from 0x0
    # gets 62K (the sum is 66816 bytes; 65K is WCH's rounding).
    ChipInfo("CH32M007E8R6", 62, 8, 48, "QSOP24", CH32V00X_M007),
    ChipInfo("CH32M007E8U7", 62, 8, 48, "QFN26C3", CH32V00X_M007),
    ChipInfo("CH32M007G8R6", 62, 8, 48, "QSOP28", CH32V00X_M007),
    ChipInfo("CH32M007K8U7", 62, 8, 48, "QFN32", CH32V00X_M007),
    # CH32V103
    ChipInfo("CH32V103C6T6", 32, 10, 72, "LQFP48", CH32V103),
    ChipInfo("CH32V103C8U6", 64, 20, 72, "QFN48", CH32V103),
    ChipInfo("CH32V103C8T6", 64, 20, 72, "LQFP48", CH32V103),
    ChipInfo("CH32V103R8T6", 64, 20, 72, "LQFP64M", CH32V103),
    # CH32V203
    # Note. These seem to actually all have 224K of flash, just the first 32, 64 or 128K being fast 
    ChipInfo("CH32V203F6P6", 32, 10, 144, "TSSOP20", CH32V203),
    ChipInfo("CH32V203F8P6", 64, 20, 144, "TSSOP20", CH32V203),
    ChipInfo("CH32V203F8U6", 64, 20, 144, "QFN20X3", CH32V203),
    ChipInfo("CH32V203G6U6", 32, 10, 144, "QFN28X4", CH32V203),
    ChipInfo("CH32V203G8R6", 64, 20, 144, "QSOP28", CH32V203),
    ChipInfo("CH32V203K6T6", 32, 10, 144, "LQFP32", CH32V203),
    ChipInfo("CH32V203K8T6", 64, 20, 144, "LQFP32", CH32V203),
    ChipInfo("CH32V203K8U7", 64, 20, 144, "QFN32", CH32V203),
    ChipInfo("CH32V203C6T6", 32, 10, 144, "LQFP48", CH32V203),
    ChipInfo("CH32V203C6U6", 32, 10, 144, "QFN48X7", CH32V203),
    ChipInfo("CH32V203C8T6", 64, 20, 144, "LQFP48", CH32V203),
    ChipInfo("CH32V203C8U6", 64, 20, 144, "QFN48X7", CH32V203),
    ChipInfo("CH32V203RBT6", 128, 64, 144, "LQFP64M", CH32V203),
    # CH32V205
    ChipInfo("CH32V205CCT6", 256, 32, 192, "LQFP48", CH32V205),
    ChipInfo("CH32V205RCT6", 256, 32, 192, "LQFP64", CH32V205),
    ChipInfo("CH32V205VCT6", 256, 32, 192, "LQFP100", CH32V205),
    ChipInfo("CH32V203CCT6", 256, 32, 192, "LQFP48", CH32V205),
    # CH32V208
    ChipInfo("CH32V208GBU6", 128, 64, 144, "QFN28X4", CH32V208),
    ChipInfo("CH32V208CBU6", 128, 64, 144, "QFN48X5", CH32V208),
    ChipInfo("CH32V208RBT6", 128, 64, 144, "LQFP64M", CH32V208),
    ChipInfo("CH32V208WBU6", 128, 64, 144, "QFN68X8", CH32V208),
    # CH32V30x
    ChipInfo("CH32V303CBT6", 128, 32, 144, "LQFP48", CH32V303),
    ChipInfo("CH32V303RBT6", 128, 32, 144, "LQFP64M", CH32V303),
    ChipInfo("CH32V303RCT6", 256, 64, 144, "LQFP64M", CH32V303),
    ChipInfo("CH32V303RCT7", 256, 64, 144, "LQFP64M", CH32V303),
    ChipInfo("CH32V303VCT6", 256, 64, 144, "LQFP100", CH32V303),
    ChipInfo("CH32V305FBP6", 128, 32, 144, "TSSOP20", CH32V305),
    ChipInfo("CH32V305GBU6", 128, 32, 144, "QFN28", CH32V305),
    ChipInfo("CH32V305CCT6", 256, 64, 144, "LQFP48", CH32V305),
    ChipInfo("CH32V305RBT6", 128, 32, 144, "LQFP64M", CH32V305),
    ChipInfo("CH32V307RCT6", 256, 64, 144, "LQFP64M", CH32V307),
    ChipInfo("CH32V307WCU6", 256, 64, 144, "QFN68", CH32V307),
    ChipInfo("CH32V307VCT6", 256, 64, 144, "LQFP100", CH32V307),
    # CH32V317
    ChipInfo("CH32V317TCU6", 256, 64, 144, "QFN36C4", CH32V317),
    ChipInfo("CH32V317WCU6", 256, 64, 144, "QFN68", CH32V317),
    ChipInfo("CH32V317VCT6", 256, 64, 144, "LQFP100", CH32V317),
    # CH32V407 (512K zero-wait flash, 200K zero-wait SRAM, max 200 MHz; KEU6: 480K flash)
    ChipInfo("CH32V407RET6", 512, 200, 200, "LQFP64", CH32V407),
    ChipInfo("CH32V407VET6", 512, 200, 200, "LQFP100", CH32V407),
    ChipInfo("CH32V407WEU6", 512, 200, 200, "QFN68", CH32V407),
    ChipInfo("CH32V407KEU6", 480, 200, 200, "QFN32", CH32V407),
    # CH32V467 (CH32V407 + 4M/8M extended PSRAM)
    ChipInfo("CH32V467RET6", 512, 200, 200, "LQFP64", CH32V467),
    ChipInfo("CH32V467VET6", 512, 200, 200, "LQFP100", CH32V467),
    ChipInfo("CH32V467WEU6", 512, 200, 200, "QFN68", CH32V467),
    # CH32X315 / CH32X305 (64K SRAM). Their 480K flash is 192K of zero-wait application
    # area plus 288K of non-zero-wait data area (CH32X315DS0); only the first
    # is for code, as in the WCH linker scripts.
    # The core runs at its rated 480 MHz with HCLK at 240 MHz (HCLK is limited to
    # 312.5 MHz). The WCH EVT examples use 240 MHz for both.
    ChipInfo("CH32X315MCU6", 192, 64, 480, "QFN76", CH32X315),
    ChipInfo("CH32X315WCU6", 192, 64, 480, "QFN68X7", CH32X315),
    ChipInfo("CH32X315CCU6", 192, 64, 480, "QFN48", CH32X315),
    # CH32X305 (CH32X315 without the USB 3.0 / USBSS block)
    ChipInfo("CH32X305RCT6", 192, 64, 480, "LQFP64", CH32X305),
    # CH32X035/3
    ChipInfo("CH32X035R8T6", 62, 20, 48, "LQFP64M", CH32X035),
    ChipInfo("CH32X035C8T6", 62, 20, 48, "LQFP48", CH32X035),
    ChipInfo("CH32X035G8U6", 62, 20, 48, "QFN28", CH32X035),
    ChipInfo("CH32X035G8R6", 62, 20, 48, "QSOP28", CH32X035),
    ChipInfo("CH32X035F8U6", 62, 20, 48, "QFN20", CH32X035),
    ChipInfo("CH32X035F7P6", 62, 20, 48, "TSSOP20", CH32X035),
    ChipInfo("CH32X035D8U6", 62, 20, 48, "QFN12", CH32X035),
    ChipInfo("CH32X033F8P6", 62, 20, 48, "TSSOP20", CH32X035),
    # CH32L10x
    ChipInfo("CH32L103F8P6", 64, 20, 96, "TSSOP20", CH32L103),
    ChipInfo("CH32L103F8U6", 64, 20, 96, "QFN20", CH32L103),
    ChipInfo("CH32L103G8R6", 64, 20, 96, "QSOP28", CH32L103),
    ChipInfo("CH32L103K8U6", 64, 20, 96, "QFN32", CH32L103),
    ChipInfo("CH32L103K8U7", 64, 20, 96, "QFN32", CH32L103),
    ChipInfo("CH32M103G8R6", 64, 20, 96, "QSOP28", CH32L103),
    ChipInfo("CH32L103C8T6", 64, 20, 96, "LQFP48", CH32L103),
    # CH32H41x (960K nonzero-wait-state flash), 400 MHz V5F, 100 MHz on V3F.
    #
    # Five parts, from the "Resource differences" table of the datasheet
    # (CH32H417DS0, section 1) and the family list at
    # https://www.wch-ic.com/products/CH32H417.html. The part numbers change
    # with the series, not just the package: REU6 is a CH32H415 and RDU6 is a
    # CH32H416. There is no CH32H417REU6, which this list used to claim.
    #
    # CH32H416RDU6 is the one with less flash: 480K where the rest have 960K.
    ChipInfo("CH32H417QEU6", 960, 128, 400, "QFN128", CH32H417),
    ChipInfo("CH32H417MEU6", 960, 128, 400, "QFN88", CH32H417),
    ChipInfo("CH32H417WEU6", 960, 128, 400, "QFN68", CH32H417),
    ChipInfo("CH32H416RDU6", 480, 128, 400, "QFN60X6", CH32H417),
    ChipInfo("CH32H415REU6", 960, 128, 400, "QFN60X6", CH32H417),
]

def get_chip(name: str) -> Optional[ChipInfo]:
    for c in chip_db:
        if c.name.lower() == name.lower():
            return c
    return None

@dataclass
class KnownBoard:
    file_name: str
    board_name: str
    chip: ChipInfo
    url: str
    vendor: str
    add_info: Optional[Dict[str, Any]] = field(default_factory=dict)
    clock_source: str = "hsi+pll"
    extra_flags: list[str] = field(default_factory=list)

def metro_ch32v4x7(chip: str) -> KnownBoard:
    """Adafruit Metro CH32V407 / CH32V467 (rev A): CH32V407RET6 or CH32V467RET6,
    25 MHz crystal, USB on USBHS1. Only the ch32-community Arduino core has a
    variant (CH32V4x7/ADAFRUIT_METRO), set up as in its boards.txt.

    The boards ship with TinyUF2 in the first 32 KB, so sketches are linked at
    0x8000 and uploaded as UF2 to the bootloader's drive (double-tap RESET, or
    the sketch's USB serial port at 1200 baud). A WCH-Link on SWIO (PA13) is
    for debugging and for installing the bootloader.
    Arduino only: the other frameworks would link at 0 over the bootloader.
    """
    num = chip[-3:]  # 407 / 467
    # sketch USB IDs and TinyUF2's IDs, from the core's boards.txt and TinyUF2's
    # ports/ch32v4x7 (Adafruit's allocation)
    app_pid, uf2_pid = {"407": ("0x817D", "0x017D"), "467": ("0x817F", "0x017F")}[num]
    return KnownBoard(
        f"adafruit_metro_ch32v{num}", f"Adafruit Metro CH32V{num}", get_chip(f"{chip}RET6"),
        "https://github.com/ch32-community/arduino_core_ch32/tree/main/variants/CH32V4x7/ADAFRUIT_METRO",
        "Adafruit", {
            "frameworks": ["arduino"],
            "build.core": "ch32-community",
            # HCLK 100 MHz from the 200 MHz PLL: the I3C Wire needs it. 200 MHz
            # works too (board_build.f_cpu = 200000000L), without Wire.
            "build.f_cpu": "100000000L",
            "build.arduino": {
                "ch32-community": {
                    "variant": "CH32V4x7/ADAFRUIT_METRO",
                    "variant_h": "variant_ADAFRUIT_METRO.h",
                    "usb_vid": "0x239A",
                    "usb_pid": app_pid,
                    "usb_manufacturer": "Adafruit",
                    "usb_product": f"Adafruit Metro CH32V{num}",  # as the variant
                }
            },
            "build.hwids": [["0x239A", app_pid], ["0x239A", uf2_pid], ["0x1A86", "0x8010"]],
            # UF2 family CH32V4X7 (registered in Microsoft's UF2 list)
            "build.uf2_family": "0x7b8c32a7",
            "upload.offset_address": "0x8000",
            "upload.maximum_size": 480 * 1024,
            "upload.protocol": "uf2",
            "upload.protocols": ["uf2", "wch-link"],
            "upload.use_1200bps_touch": True,
            # Board-ID in the bootloader drive's INFO_UF2.TXT
            "upload.uf2_board_id": f"Metro-CH32V{num}-RevA",
        },
        clock_source="hse+pll",
        extra_flags=[
            f"-DARDUINO_ADAFRUIT_METRO_CH32V{num}",
            # as boards.txt: a plain number, which TinyUSB's CH32V4x7 port
            # checks with #if (the SDK's own default is a cast expression)
            "-DHSE_VALUE=25000000",
            # USB CDC Serial through TinyUSB on USBHS1
            "-DPIO_FRAMEWORK_ARDUINO_USBHS",
            "-DSERIAL_UART_INSTANCE=1",
            "-DWIRE_I3C",
            "-DOPT_I2C_SLAVE=1",
        ])


known_boards: List[KnownBoard] = [
    # XPU Labs "Petros" CH32V467 board (sold by AnalogLamb): CH32V467WEU6 (chip
    # ID 0x46740011), 25 MHz crystal, on-board WCH-LinkE whose serial port is
    # on USART1 (PA9/PA10, Arduino's Serial), two USB HS ports, Ethernet.
    # Arduino uses the ch32-community core, which has a variant for the board;
    # the openwch core only has the CH32V407VET6's, with pins that the QFN68
    # package doesn't have. That core runs at 100 MHz, which its Wire (I3C)
    # needs; the SDK frameworks don't have 100 MHz and use 200 MHz.
    KnownBoard("xpulabs_petros_ch32v467", "XPU Labs Petros CH32V467", get_chip("CH32V467WEU6"),
               "https://www.analoglamb.com/products/petros-ch32v467-risc-v-dual-usb2-0-development-board",
               "XPU Labs", {
                   "build.core": "ch32-community",
                   "build.arduino": {
                       "openwch": {
                           "variant": "CH32V4x7/CH32V407VET6",
                           "variant_h": "variant_CH32V407VET6.h"
                       },
                       "ch32-community": {
                           "variant": "CH32V4x7/XPULABS_PETROS_CH32V467",
                           "variant_h": "variant_XPULABS_PETROS_CH32V467.h",
                           "f_cpu": "100000000L"
                       }
                   },
               },
               clock_source="hse+pll",
               # as in the core's boards.txt
               extra_flags=["-DARDUINO_XPULABS_PETROS_CH32V467", "-DHSE_VALUE=25000000",
                            "-DWIRE_I3C", "-DOPT_I2C_SLAVE=1"]),
    KnownBoard("ch32v003f4p6_evt_r0", "CH32V003F4P6-EVT-R0", get_chip("CH32V003F4P6"),
               "https://www.aliexpress.com/item/1005004895791296.html", "W.CH", {
                       "build.arduino": {
                            "openwch": {
                                "variant": "CH32V00x/CH32V003F4",
                                "variant_h": "variant_CH32V003F4.h"
                            }
                        }
                   }),
    KnownBoard("UIAPduino_Pro_Micro_CH32V003_v1dot4", "UIAPduino Pro Micro CH32V003 v1.4", get_chip("CH32V003F4P6"),
            "https://www.uiap.jp/uiapduino/pro-micro/ch32v003/v1dot4", "UIAP, Umeta & Ikki Automotive Parts", {
                    # Ships with an rv003usb-style USB HID bootloader (1209:B803),
                    # which minichlink reaches with -c 0x1209b803. It only stays
                    # in the bootloader when reset is held while plugging in
                    # (release it afterwards); a plain power-up runs the
                    # firmware. -W 60: if neither the bootloader nor a sketch
                    # that can reboot into it is found, minichlink asks to
                    # re-plug the board with the button held and waits 60 s.
                    # A WCH-LinkE still works with upload_protocol = wch-link.
                    "upload.protocol": "minichlink",
                    "upload.minichlink_flags": ["-c", "0x1209b803", "-W", "60"],
                    "build.hwids": [["0x1209", "0xB803"], ["0x1A86", "0x8010"]],
                    "build.arduino": {
                        "openwch": {
                            "variant": "CH32V00x/CH32V003F4",
                            "variant_h": "variant_CH32V003F4.h"
                        }
                    }
                }),
    KnownBoard("suzuno32rv", "BitTradeOne Suzuno32RV", get_chip("CH32V203C8T6"),
               "https://www.github.com/verylowfreq/board_suzuno32rv", "BitTradeUno", {
                       "build.arduino": {
                            "openwch": {
                                "variant": "CH32V20x/CH32V203C8",
                                "variant_h": "variant_CH32V203C8.h"
                            }
                        },
                        "upload.protocol": "isp"
                   }, clock_source="hse+pll"),
    KnownBoard("adafruit_qtpy_ch32v203", "Adafruit QT Py CH32V203", get_chip("CH32V203G6U6"),
               "https://www.adafruit.com/product/5996", "Adafruit", {
                       "build.arduino": { 
                            "openwch": { 
                                "variant": "CH32V20x/CH32V203G6_ADAFRUIT_QTPY", 
                                "variant_h": "variant_CH32V203G6_ADAFRUIT_QTPY.h"
                            },
                            "ch32-community": {
                                "variant": "CH32V20x/CH32V203G6_ADAFRUIT_QTPY",
                                "variant_h": "variant_CH32V203G6_ADAFRUIT_QTPY.h"
                            }
                        },
                        "upload.protocol": "isp"
                   }),
    *[metro_ch32v4x7(chip) for chip in ("CH32V407", "CH32V467")],
    KnownBoard("ch32v203c8t6_evt_r0", "CH32V203C8T6-EVT-R0", get_chip("CH32V203C8T6"),
               "https://www.aliexpress.com/item/1005004895791296.html", "W.CH", clock_source="hse+pll"),
    KnownBoard("ch32v307_evt", "CH32V307 EVT", get_chip("CH32V307VCT6"),
               "https://www.aliexpress.com/item/1005004511264952.html", "SCDZ", clock_source="hse+pll"),
    KnownBoard("ch32x035c8t6_evt_r0", "CH32X035C8T6-EVT-R0", get_chip("CH32X035C8T6"), 
               "https://www.aliexpress.com/item/1005005793197807.html", "W.CH"),
    KnownBoard("ch32x035f8u6_evt_r0", "CH32X035F8U6-EVT-R0", get_chip("CH32X035F8U6"), 
               "https://www.aliexpress.com/item/1005005793197807.html", "W.CH"),
    KnownBoard("ch32x035g8u6_evt_r0", "CH32X035G8U6-EVT-R0", get_chip("CH32X035G8U6"), 
               "https://www.aliexpress.com/item/1005005793197807.html", "W.CH"),
    KnownBoard("usb_pdmon_ch32x035g8u6", "USB PDMon", get_chip("CH32X035G8U6"), 
               "https://github.com/dragonlock2/kicadboards/tree/main/breakouts/usb_pdmon", "Matthew Tran"),
    KnownBoard("ch32l103c8t6_evt_r0", "CH32L103C8T6-EVT-R0", get_chip("CH32L103C8T6"),
               "https://ja.aliexpress.com/item/1005006671545123.html", "W.CH", clock_source="hse+pll"),
    # CH32H417QEU6 EVT board for the ch32h4 Arduino core
    # (Community-PIO-CH32V/ArduinoCore-CH32H4), set up as its boards.txt: the
    # V3F core, hard float, 912K flash (the "0k filesystem" menu entry) and
    # 896K for data. The core brings its own macros, startup and linker script.
    KnownBoard("ch32h417qeu6_evt_r0", "CH32H417QEU6-R0-1v1", get_chip("CH32H417QEU6"),
               "https://www.wch-ic.com/products/CH32H417.html", "WCH", {
                   "frameworks": ["arduino"],
                   "build.core": "ch32h4",
                   "build.cpu_core": "v3f",
                   "build.extra_flags": "-DCH32H417 -DCH32H41x -DARDUINO_ARCH_CH32H4",
                   "build.variant": "CH32H417QEU6_EVT_R0",
                   "build.package": "CH32H417QEU6",
                   "build.floating_point": "hard",
                   # The sketch runs on the V5F: debug that core (GDB port 3334
                   # of wch-dual-core.cfg), the V3F only starts it.
                   "debug": {"onboard_tools": ["wch-link"], "openocd_config": "wch-dual-core.cfg",
                             "openocd_preload": True, "openocd_unfreeze": True, "core": "v5f"},
                   "upload.maximum_ram_size": 896 * 1024,
                   "upload.maximum_size": 912 * 1024,
                   "upload.protocols": ["wlink", "wch-link", "isp"],
               }, clock_source="hse+pll"),
]

# Describe known OpenWCH Arduino variants so that we can auto-add them
@dataclass
class OpenWCHVariant:
    mcu: str
    variant_folder: str
    variant_h: str
    extra_macros: Optional[str] = None
    # linker script in the core's system/<series>/SRC/Ld/, if not Link.ld
    ldscript: Optional[str] = None
    # make this core the board's default Arduino core. False for chips that
    # only borrow the variant of a bigger package of the same chip, whose
    # default stays the core that has a proper variant for them.
    default_core: bool = True
known_openwchcore_variants: List[OpenWCHVariant] = [
    OpenWCHVariant("ch32v003f4", "CH32V00x/CH32V003F4", "variant_CH32V003F4.h"),
    OpenWCHVariant("ch32v103r8t6", "CH32V10x/CH32V103R8T6", "variant_CH32V103R8T6.h", "-DCH32V10x_3V3"),
    OpenWCHVariant("ch32v203c6", "CH32V20x/CH32V203C6", "variant_CH32V203C6.h"),
    OpenWCHVariant("ch32v203c8", "CH32V20x/CH32V203C8", "variant_CH32V203C8.h"),
    OpenWCHVariant("ch32v203g6", "CH32V20x/CH32V203G6", "variant_CH32V203G6.h"),
    OpenWCHVariant("ch32v203g8", "CH32V20x/CH32V203G8", "variant_CH32V203G8.h"),
    OpenWCHVariant("ch32v203rb", "CH32V20x/CH32V203RB", "variant_CH32V203RB.h"),
    OpenWCHVariant("ch32v307vct6", "CH32V30x/CH32V307VCT6", "variant_CH32V307VCT6.h", "-DCH32V30x_C"),
    # the board already defines CH32V30x_D8
    OpenWCHVariant("ch32v303cbt6", "CH32V30x/CH32V303CBT6", "variant_CH32V303CBT6.h", ldscript="Link_v303.ld"),
    OpenWCHVariant("ch32v407vet6", "CH32V4x7/CH32V407VET6", "variant_CH32V407VET6.h"),
    # The CH32V467 is a CH32V407 with 8 MB PSRAM, same pins and peripherals.
    OpenWCHVariant("ch32v467vet6", "CH32V4x7/CH32V407VET6", "variant_CH32V407VET6.h"),
    OpenWCHVariant("ch32x035g8u", "CH32X035/CH32X035G8U", "variant_CH32X035G8U.h"),
    OpenWCHVariant("ch32l103c8t6", "CH32L10x/CH32L103C8T6", "variant_CH32L103C8T6.h"),
    OpenWCHVariant("ch32v006k8", "CH32VM00X/CH32V006K8", "variant_CH32V006K8.h"),
    # No variant of their own in the openwch core: the variant of the same chip
    # in a bigger package. Only the pins of the smaller package can be used.
    OpenWCHVariant("ch32v003a4", "CH32V00x/CH32V003F4", "variant_CH32V003F4.h", default_core=False),
    OpenWCHVariant("ch32v003j4", "CH32V00x/CH32V003F4", "variant_CH32V003F4.h", default_core=False),
    OpenWCHVariant("ch32v307rct6", "CH32V30x/CH32V307VCT6", "variant_CH32V307VCT6.h", "-DCH32V30x_C", default_core=False),
    OpenWCHVariant("ch32v307wcu6", "CH32V30x/CH32V307VCT6", "variant_CH32V307VCT6.h", "-DCH32V30x_C", default_core=False),
    # The QFN68 package of the variant's LQFP100 chip: PC6-PC9, PD0, PD1,
    # PD3-PD15 (on the CH32V407WEU6 without PD8) and PE2-PE7 are not bonded out
    # (GPIO_IPD_Unused() in WCH's SDK), so the variant's pins there do nothing.
    OpenWCHVariant("ch32v407weu6", "CH32V4x7/CH32V407VET6", "variant_CH32V407VET6.h", default_core=False),
    OpenWCHVariant("ch32v467weu6", "CH32V4x7/CH32V407VET6", "variant_CH32V407VET6.h", default_core=False),
]

# Variants of the ch32-community fork of the openwch core
# (https://github.com/ch32-community/arduino_core_ch32), selected with
# board_build.core = ch32-community. Same fields as above; the board JSON gets
# them as build.arduino.ch32-community. The extra macros of a chip are already
# set by its openwch variant above.
known_ch32community_variants: List[OpenWCHVariant] = [
    OpenWCHVariant("ch32v003f4", "CH32V00x/CH32V003F4", "variant_CH32V003F4.h"),
    OpenWCHVariant("ch32v003a4", "CH32V00x/CH32V003A4", "variant_CH32V003A4.h"),
    OpenWCHVariant("ch32v003j4", "CH32V00x/CH32V003J4", "variant_CH32V003J4.h"),
    OpenWCHVariant("ch32v002a4", "CH32VM00X/CH32V002A4", "variant_CH32V002A4.h", ldscript="LinkV002.ld"),
    OpenWCHVariant("ch32v002d4", "CH32VM00X/CH32V002D4", "variant_CH32V002D4.h", ldscript="LinkV002.ld"),
    OpenWCHVariant("ch32v002f4", "CH32VM00X/CH32V002F4", "variant_CH32V002F4.h", ldscript="LinkV002.ld"),
    OpenWCHVariant("ch32v002j4", "CH32VM00X/CH32V002J4", "variant_CH32V002J4.h", ldscript="LinkV002.ld"),
    OpenWCHVariant("ch32v006e8", "CH32VM00X/CH32V006E8", "variant_CH32V006E8.h"),
    OpenWCHVariant("ch32v006f8", "CH32VM00X/CH32V006F8", "variant_CH32V006F8.h"),
    OpenWCHVariant("ch32v006k8", "CH32VM00X/CH32V006K8", "variant_CH32V006K8.h"),
    OpenWCHVariant("ch32m007e8", "CH32VM00X/CH32M007E8", "variant_CH32M007E8.h"),
    OpenWCHVariant("ch32v103r8t6", "CH32V10x/CH32V103R8T6", "variant_CH32V103R8T6.h"),
    OpenWCHVariant("ch32v203c6", "CH32V20x/CH32V203C6", "variant_CH32V203C6.h"),
    OpenWCHVariant("ch32v203c8", "CH32V20x/CH32V203C8", "variant_CH32V203C8.h"),
    OpenWCHVariant("ch32v203g6", "CH32V20x/CH32V203G6", "variant_CH32V203G6.h"),
    OpenWCHVariant("ch32v203g8", "CH32V20x/CH32V203G8", "variant_CH32V203G8.h"),
    OpenWCHVariant("ch32v203rb", "CH32V20x/CH32V203RB", "variant_CH32V203RB.h"),
    OpenWCHVariant("ch32v307vct6", "CH32V30x/CH32V307VCT6", "variant_CH32V307VCT6.h"),
    OpenWCHVariant("ch32v307rct6", "CH32V30x/CH32V307VCT6", "variant_CH32V307VCT6.h", default_core=False),
    OpenWCHVariant("ch32v307wcu6", "CH32V30x/CH32V307VCT6", "variant_CH32V307VCT6.h", default_core=False),
    OpenWCHVariant("ch32x035g8u", "CH32X035/CH32X035G8U", "variant_CH32X035G8U.h"),
    OpenWCHVariant("ch32x033f8p", "CH32X035/CH32X033F8P", "variant_CH32X033F8P.h"),
    OpenWCHVariant("ch32l103c8t6", "CH32L10x/CH32L103C8T6", "variant_CH32L103C8T6.h"),
]

# Variants of Deqing Sun's fork of the CH32duino core
# (https://github.com/DeqingSun/arduino_core_ch32), selected with
# board_build.core = deqingsun: the only Arduino core with the CH572 and
# CH573. One variant per chip (its EVT board's pins); the board JSON gets them
# as build.arduino.deqingsun. The CH570 is a CH572 without BLE (same SDK,
# core and memory) and uses the CH572's variant and system files. The CH58x
# (system/CH58x, WCH's CH583 EVT) has one variant per package: QFN28
# (CH582F) and QFN48 (CH582M, CH583M). The CH581 (192 KB) isn't supported:
# WCH's linker script has the 448 KB of the others.
known_deqingsun_variants: List[OpenWCHVariant] = [
    OpenWCHVariant("ch570", "CH572/CH572", "variant_CH572.h"),
    OpenWCHVariant("ch572", "CH572/CH572", "variant_CH572.h"),
    OpenWCHVariant("ch573", "CH573/CH573", "variant_CH573.h"),
    OpenWCHVariant("ch582f", "CH58x/CH582F", "variant_CH582F.h"),
    OpenWCHVariant("ch582m", "CH58x/CH58xM", "variant_CH58xM.h"),
    OpenWCHVariant("ch583m", "CH58x/CH58xM", "variant_CH58xM.h"),
]

def add_openwch_arduino_info(base_json: dict[str, Any], patch_info: dict[str, Any], info:ChipInfo, board_name: str):
    chip_l = info.name.lower()
    matching_variants = list(filter(lambda candidate: chip_l.startswith(candidate.mcu), known_openwchcore_variants))
    if len(matching_variants) == 0:
        return 
    if len(matching_variants) > 1:
        print("Warning: Multiple matches for chip")
        return
    # only one match now
    matching_variant = matching_variants[0]
    if "arduino" not in base_json["frameworks"]:
        base_json["frameworks"].append("arduino")
    if matching_variant.default_core or "core" not in base_json["build"]:
        base_json["build"]["core"] = "openwch"
    if "build.arduino" in patch_info and "openwch" in patch_info["build.arduino"]:
        print("Info: Not overriding already set OpenWCH settings")
        return
    else:
        patch_info.update( {
            "build.arduino": { 
                "openwch": { 
                    "variant": matching_variant.variant_folder, 
                    "variant_h": matching_variant.variant_h
                }
            }   
        })
        if matching_variant.ldscript is not None:
            patch_info["build.arduino"]["openwch"]["ldscript"] = matching_variant.ldscript
    if matching_variant.extra_macros is not None:
        base_json["build"]["extra_flags"] += matching_variant.extra_macros

def add_ch32community_arduino_info(base_json: dict[str, Any], patch_info: dict[str, Any], info: ChipInfo):
    chip_l = info.name.lower()
    matching_variants = [v for v in known_ch32community_variants if chip_l.startswith(v.mcu)]
    if len(matching_variants) != 1:
        if len(matching_variants) > 1:
            print("Warning: Multiple ch32-community variants for chip")
        return
    matching_variant = matching_variants[0]
    if "arduino" not in base_json["frameworks"]:
        base_json["frameworks"].append("arduino")
    # the default core only where no other core supports the chip
    if "core" not in base_json["build"]:
        base_json["build"]["core"] = "ch32-community"
    # next to the openwch settings, in a copy (patch_info may share its dicts
    # with known_boards)
    arduino = dict(patch_info.get("build.arduino", {}))
    if "ch32-community" in arduino:
        print("Info: Not overriding already set ch32-community settings")
        return
    arduino["ch32-community"] = {
        "variant": matching_variant.variant_folder,
        "variant_h": matching_variant.variant_h
    }
    if matching_variant.ldscript is not None:
        arduino["ch32-community"]["ldscript"] = matching_variant.ldscript
    patch_info["build.arduino"] = arduino

def add_deqingsun_arduino_info(base_json: dict[str, Any], patch_info: dict[str, Any], info: ChipInfo):
    chip_l = info.name.lower()
    matching_variants = [v for v in known_deqingsun_variants if chip_l.startswith(v.mcu)]
    if len(matching_variants) != 1:
        return
    matching_variant = matching_variants[0]
    if "arduino" not in base_json["frameworks"]:
        base_json["frameworks"].append("arduino")
    if "core" not in base_json["build"]:
        base_json["build"]["core"] = "deqingsun"
    # The core's precompiled libraries (CH572BlePeripheral: src/QingKe-V3C/)
    # are in a folder named after boards.txt's build.mcu, the core type;
    # PlatformIO looks for build.mcu or build.cpu there.
    base_json["build"]["cpu"] = {"ch570": "QingKe-V3C", "ch572": "QingKe-V3C", "ch573": "QingKe-V3A",
                                 "ch582f": "QingKe-V4A", "ch582m": "QingKe-V4A",
                                 "ch583m": "QingKe-V4A"}[matching_variant.mcu]
    arduino = dict(patch_info.get("build.arduino", {}))
    if "deqingsun" in arduino:
        return
    arduino["deqingsun"] = {
        "variant": matching_variant.variant_folder,
        "variant_h": matching_variant.variant_h
    }
    patch_info["build.arduino"] = arduino

# Chips whose code flash and SRAM share one memory block, split by the option
# bytes (USER[7:5], RM "User option bytes" / FLASH_OBR SRAM_CODE_MODE). Listed
# in the order of the WCH-Link's split modes (wlink rom-ram-split), as
# [flash, RAM] in KB. The upload and debug session set the mode that matches
# board_upload.maximum_size / maximum_ram_size. The 110b mode of newer
# CH32V30x lots (128 KB + 192 KB) cannot be set through the WCH-Link and is
# not listed. CH32V305 and CH32V303CB/RB have no split.
# The first one is mode 0, on the CH32V4x7 mode 2 (platform.py, memory_splits).
#
# The flash of a split is only its zero-wait part, which the chip copies from
# the code flash into fast memory at reset. The code flash goes on behind it,
# slower (non-zero-wait): "code_flash" in KB, from the datasheets (480 KB minus
# the zero-wait size is the non-zero-wait area on the V208 and V30x, 224 KB
# minus it on the V203). Boards default to all of it (maximum_size); the split
# is chosen by the RAM size. "flash" overrides that default, in KB.
MEMORY_SPLITS = {
    # CH32V303RC/VC, CH32V307RC/WC/VC, CH32V317
    ("ch32v303rc", "ch32v303vc", "ch32v307", "ch32v317"): {
        "code_flash": 480,
        "splits": [[192, 128], [224, 96], [256, 64], [288, 32]],
    },
    # CH32V20x_D8 (CH32V203RB)
    ("ch32v203rb",): {
        "code_flash": 224,
        "splits": [[128, 64], [144, 48], [160, 32], [160, 32]],
    },
    # CH32V20x_D8W (CH32V208): 448 KB like WCH's projects (the BLE stack alone
    # is ~144 KB); the last 32 KB are for data, e.g. the BLE bonding data
    ("ch32v208",): {
        "code_flash": 480,
        "flash": 448,
        "splits": [[128, 64], [144, 48], [160, 32], [160, 32]],
    },
    # CH32V407/V467: 512 KB, not all of it. Vector instructions (and 64-bit
    # DMA) can only access the flash behind the zero-wait part on newer lots
    # (RM 1.2.1), and the compiler may use them for any constant data.
    ("ch32v407r", "ch32v407v", "ch32v407w", "ch32v467"): {
        "code_flash": 992,
        "flash": 512,
        "splits": [[512, 200], [576, 136]],
    },
    # CH32V407KEU6: 480 KB, all zero-wait; its datasheet recommends to keep
    # RAM_CODE_MOD at 0
    ("ch32v407k",): {
        "code_flash": 480,
        "splits": [[480, 200]],
    },
}

# Chips without a split whose code flash is bigger than the datasheet's flash:
# the CH32V20x_D6 (CH32V203F6...C8) all have 224 KB (RM memory map: "Code
# FLASH 224KB max, includes 0 wait and non-0 waiting areas"); only the first
# 32 or 64 KB are zero-wait. Read back in full on a CH32V203C8T6. Boards
# default to all of it: a firmware that fits the zero-wait part stays there.
CODE_FLASH = {
    tuple("ch32v203" + p for p in ("f6", "f8", "g6", "g8", "k6", "k8", "c6", "c8")): 224,
}

# Zephyr (framework-zephyr, upstream Zephyr) boards for chips that are exactly
# the chip of one of Zephyr's WCH boards: same package, flash and RAM. Zephyr's
# board decides the console UART and the LED aliases; the clock source and the
# flash size come from our board (builder/frameworks/zephyr.py). Other chips,
# also of the same series, would need their own Zephyr board definition.
#
# The second value is the address Zephyr links the flash at. On the QingKe
# V3A, V4C and V4F (CH32V103, V20x, V30x), Zephyr's startup jumps from the
# reset vector to the flash alias at 0x08000000. On the V2A, V2C and V4B, the
# flash is linked at 0, as with the other frameworks: breakpoints at the alias
# are not hit on the CH32V003.
ZEPHYR_BOARDS = {
    "ch32v003f4p6": ("ch32v003evt", "0x00000000"),
    "ch32v006k8u6": ("ch32v006evt", "0x00000000"),
    "ch32v103c8t6": ("ch32v103evt", "0x08000000"),
    "ch32v203c8t6": ("ch32v203c8t6evt", "0x08000000"),
    "ch32v303vct6": ("ch32v303vct6_evt", "0x08000000"),
    "ch32v305fbp6": ("ch32v305f_evt_r0", "0x08000000"),
    "ch32v307vct6": ("ch32v307v_evt_r1", "0x08000000"),
}


def create_board_json(info: ChipInfo, board_name:str, output_path: str, patch_info: Optional[Dict[str, Any]] = None, addtl_extra_flags:List[str] = None, clock_soure: str = "hsi+pll"):
    # simplifies things later
    if patch_info is None:
        patch_info = dict()
    arch, abi = info.get_riscv_arch_and_abi()
    KNOWN_DUALCORE_NAMES = ["ch32h41"]
    is_dual_core = any([info.name.lower().startswith(known_name) for known_name in KNOWN_DUALCORE_NAMES])
    base_json = {
        "build": {
            "f_cpu": str(info.freq_mhz * 1000_000) + "L",
            "extra_flags": "",
            "hwids": [
                [
                    "0x1A86",
                    "0x8010"
                ]
            ],
            "mabi": abi,
            "march": arch,
            "mcu": info.name.lower(),
            "series": info.exact_series().lower(),
            "spl_series": info.spl_series(),
            "clock_source": clock_soure
        },
        "debug": {
            "onboard_tools": [
                "wch-link"
            ],
            "openocd_config": "wch-dual-core.cfg" if is_dual_core else "wch-riscv.cfg",
            "svd_path": info.get_svd_file()
        },
        "frameworks": [
            "noneos-sdk"
        ],
        "name": board_name,
        "upload": {
            "maximum_ram_size": info.sram_kb * 1024,
            "maximum_size": info.flash_kb * 1024,
            "protocols": [
                "wch-link",
                "minichlink",
                "isp",
                "wlink"
            ],
            "protocol": "wch-link"
        },
        "url": f"http://www.wch-ic.com/products/{info.exact_series().upper()}.html",
        "vendor": "W.CH"
    }
    # every series but CH32V003 can do FreeRTOS (if RAM is big enough)
    # same with Harmony LiteOS, RT-Thread and TencentOS
    chip_l = info.name.lower()
    # add in supported frameworks
    for frameworks in info.chip_type.supported_frameworks:
        if frameworks not in base_json["frameworks"]:
            base_json["frameworks"].append(frameworks)
    # ch32fun was called ch32v003fun before. Projects still saying
    # "framework = ch32v003fun" build the same way, and PlatformIO only accepts
    # a framework the board lists, so list the old name too.
    if "ch32fun" in base_json["frameworks"]:
        base_json["frameworks"].append("ch32v003fun")
    for prefixes, split_info in MEMORY_SPLITS.items():
        if chip_l.startswith(prefixes):
            base_json["upload"]["memory_split"] = [
                [flash_kb * 1024, ram_kb * 1024] for flash_kb, ram_kb in split_info["splits"]]
            base_json["upload"]["code_flash_size"] = split_info["code_flash"] * 1024
            base_json["upload"]["maximum_size"] = split_info.get("flash", split_info["code_flash"]) * 1024
    for prefixes, code_flash_kb in CODE_FLASH.items():
        if chip_l.startswith(prefixes):
            base_json["upload"]["code_flash_size"] = code_flash_kb * 1024
            base_json["upload"]["maximum_size"] = code_flash_kb * 1024
    if base_json["upload"].get("code_flash_size"):
        # The ESIG (0x1FFFF7E0) says the datasheet size; WCH's OpenOCD makes
        # its flash bank that big and skips everything above it ("no flash
        # bank found", only the verify fails) unless "wch_riscv unfreeze"
        # makes the bank 2000 KB.
        base_json["debug"]["openocd_unfreeze"] = True
    # special case some framework support and overrides
    if chip_l.startswith(("ch32v003a4", "ch32v003j4")):
        # The ch32-community core has a variant for these packages; the openwch
        # core only borrows the CH32V003F4's.
        base_json["build"]["core"] = "ch32-community"
    if chip_l.startswith("ch32v307"):
        base_json["frameworks"].append("arduino")
    if chip_l.startswith("ch32l103"):
        base_json["build"]["variant"] = "ch32l103_evt"
    if chip_l.startswith("ch32v208"):
        # WCH's OpenOCD takes the flash size from the chip's ESIG (0x1FFFF7E0),
        # which says 160 KB on the CH32V208, and programs nothing above it
        # ("no flash bank found for address 0x00028000") unless
        # "wch_riscv unfreeze" makes the bank 2000 KB (debug.openocd_unfreeze;
        # MounRiver's "non-zero wait area" option). wlink stays the default:
        # it resets the chip before writing (an Ethernet DMA wrote into the
        # firmware before) and is faster.
        base_json["upload"]["protocol"] = "wlink"
        base_json["debug"]["openocd_unfreeze"] = True
    if chip_l.startswith("ch32h41"):
        # Between two separate sections of an image (the Arduino core's V3F
        # stub at 0x0 and the V5F code from 0x8000), WCH's OpenOCD detaches the
        # probe for 500 ms without halting the chip (riscvchip 0xC6 skips the
        # halt and reset in ch32vx_write). The half-written firmware runs, and
        # once it reprograms the clocks or sleeps, the next section fails with
        # "Read-Protect Status Currently Enabled" and the probe hangs until it
        # is replugged. The upload therefore gives OpenOCD the .bin (one
        # section, builder/main.py), but wlink is the default: it handles
        # every layout and is ten times faster. GDB's load writes the sections
        # one by one too, so debugging loads with the upload tool first.
        base_json["upload"]["protocol"] = "wlink"
        base_json["debug"]["openocd_preload"] = True
        # OpenOCD's flash bank is 900 KB on this family (a built-in size, the
        # chip has 960 KB) unless "wch_riscv unfreeze" makes it 2000 KB.
        base_json["debug"]["openocd_unfreeze"] = True
    if chip_l.startswith("ch32v407") or chip_l.startswith("ch32v467"):
        base_json["build"]["core"] = "openwch"
        base_json["build"]["clock_source"] = "hse+pll"
        base_json["build"]["variant"] = "ch32v407_evt" if chip_l.startswith("ch32v407") else "ch32v467_evt"
        base_json["upload"]["protocols"] = ["wch-link"]
        base_json["url"] = "http://www.wch.cn/products/CH32V407.html"
    if chip_l.startswith("ch32x315") or chip_l.startswith("ch32x305"):
        base_json["build"]["core"] = "openwch"
        base_json["build"]["clock_source"] = "hse+pll"
        base_json["build"]["variant"] = "ch32x315_evt" if chip_l.startswith("ch32x315") else "ch32x305_evt"
        # wlink support for ch32x3x5 is not released yet (ch32-rs/wlink#127)
        base_json["upload"]["protocols"] = ["wch-link"]
        base_json["url"] = "https://www.wch-ic.com/products/CH32X315.html"
    if chip_l in ZEPHYR_BOARDS:
        zephyr_board, flash_address = ZEPHYR_BOARDS[chip_l]
        base_json["frameworks"].append("zephyr")
        base_json["build"]["zephyr"] = {"variant": zephyr_board, "flash_address": flash_address}
    if info.chip_type.fpu:
        # "f" after "a" (canonical order imafdc): rv32imacxw -> rv32imafcxw,
        # rv32imac_zba_zbb_zbc_zbs_xw -> rv32imafc_zba_zbb_zbc_zbs_xw. Every
        # toolchain of the platform (WCH's GCC 8/12/15, xPack) has ilp32f
        # libraries for these.
        base, sep, rest = arch.partition("_")
        assert base.startswith("rv32ima") and "f" not in base[4:], arch
        base_json["build"]["fpu"] = {"march": base.replace("rv32ima", "rv32imaf", 1) + sep + rest,
                                     "mabi": "ilp32f"}
    add_openwch_arduino_info(base_json, patch_info, info, board_name)
    add_ch32community_arduino_info(base_json, patch_info, info)
    add_deqingsun_arduino_info(base_json, patch_info, info)
    base_json["upload"].update(MEMORY_EXTRA.get(info.spl_series(), {}))

    # add some classification macros
    extra_flags = [
        f"-D{info.chip_without_package()}"
    ]
    if chip_l.startswith("ch5") or chip_l.startswith("ch6"):
        extra_flags += [
            f"-D{info.name[0:len('chxx')]}x{info.name[-1]}",
            f"-D{info.name[0:len('ch5')]}xx",
            f"-D{info.name[0:len('ch5x')]}X",
            f"-D{info.name[0:len('ch5x')]}x",
            f"-D{info.name[0:len('ch5xx')]}",
        ]
    else:
        if info.chip_type == CH32V00X_M007:
            extra_flags += [
                f"-DCH32V00Xx",
                f"-DCH32VM00X",
            ]
        elif info.chip_type in (CH32V407, CH32V467):
            extra_flags += [
                f"-DCH32V4X7",
                f"-DCH32V4x7",
            ]
        elif info.chip_type in (CH32X315, CH32X305):
            extra_flags += [
                f"-DCH32X3X5",
                f"-DCH32X3x5",
            ]
        elif info.chip_type == CH32V003:
            # Not CH32V00x: ch32fun and rv003usb use it for the CH32V002/004/
            # 005/006/007 (QingKe V2C), and rv003usb then builds its V00x code.
            # The Arduino cores define their series (CH32V00x) themselves.
            extra_flags += [
                f"-DCH32V00X",
            ]
        else:
            extra_flags += [
                f"-D{info.name[0:len('ch32vxx')]}X",
                f"-D{info.name[0:len('ch32vxx')]}x",
            ]
        extra_flags += [
            f"-D{info.name[0:len('ch32vxxx')]}",
        ]
        if chip_l.startswith(("ch32v203cc", "ch32m103")):
            # a chip in another chip's SDK (CH32V203CC: V205, CH32M103: L103):
            # that chip's macros as well, which pick the startup file and
            # which code written for that chip tests
            other = info.exact_series().upper()
            extra_flags += [f for f in (f"-D{other[:-1]}X", f"-D{other[:-1]}x", f"-D{other}") if f not in extra_flags]
    classification_macro = info.get_classification_macro()
    if classification_macro is not None:
        extra_flags += ["-D" + classification_macro]
    if addtl_extra_flags is not None:
        extra_flags.extend(addtl_extra_flags)
    # account for previous extra flags modifications
    if "extra_flags" in base_json["build"] and len(base_json["build"]["extra_flags"]) > 0:
        extra_flags.insert(0, base_json["build"]["extra_flags"])
    base_json["build"]["extra_flags"] = " ".join(extra_flags)
    if patch_info is not None and len(patch_info.keys()) > 0:
        for k, v in patch_info.items():
            # upmost level
            if k.count(".") == 0:
                base_json[k] = v
            # one deeper (e.g. build.extra_flags)
            if k.count(".") == 1:
                k1, k2 = k.split(".")
                base_json[k1][k2] = v
    as_str = json.dumps(base_json, indent=2, sort_keys=True)
    print("DEFINITION FOR %s:\n%s" % (board_name, as_str))
    try:
        Path(output_path).write_text(as_str, encoding='utf-8')
    except Exception as exc:
        print("Error writing board definition: %s" % repr(exc))


def main():
    # generate board JSON for all known chips directly into boards folder
    base_path = Path(__file__).parents[2].resolve() / "boards"
    # all generic chips first
    for info in chip_db:
        output_path = base_path / f"generic{info.name.upper()}.json"
        name = f"Generic {info.name.upper()}"
        # for H41x boards we have to do something special: generate 1 definition per core.
        # that is, one _V3F (master) and one _V5F (slave) config.
        # additionally, a macro has to be set (Core_V3F or Core_V5F) for the noneos-sdk code (and all frameworks.)
        # and indicate via board_build.cpu_core which core is being targeted. (v3f or v5f)
        is_h41x = info.name.lower().startswith("ch32h41")
        if is_h41x:
            # V3F version
            output_path_v3f = base_path / f"generic{info.name.upper()}_V3F.json"
            # patch in cpu_core info
            patch_dict = {"build.cpu_core": "v3f"}
            name_v3f = f"Generic {info.name.upper()} (V3F Master)"
            create_board_json(info, name_v3f, output_path_v3f, patch_dict, addtl_extra_flags=["-DCore_V3F"])
            # V5F version
            output_path_v5f = base_path / f"generic{info.name.upper()}_V5F.json"
            patch_dict = {"build.cpu_core": "v5f"}
            name_v5f = f"Generic {info.name.upper()} (V5F Slave)"
            create_board_json(info, name_v5f, output_path_v5f, patch_dict, addtl_extra_flags=["-DCore_V5F"])
            # on top of that, for projects using a single ELF for both the V3F and V5F, provide the generic board def
            create_board_json(info, name, output_path)
        else:
           create_board_json(info, name, output_path)
        #return
    # board ids under part numbers that WCH does not have, kept so existing
    # projects still build: the same board as the real part, named as outdated
    chips = {c.name: c for c in chip_db}
    for old, new in OUTDATED_BOARDS.items():
        create_board_json(chips[new], f"Generic {old} (outdated name, use generic{new})",
                          base_path / f"generic{old}.json")
    # all known boards now
    for known_board in known_boards:
        output_path = base_path / f"{known_board.file_name}.json"
        patch_dict = {"url": known_board.url, "vendor": known_board.vendor}
        patch_dict.update(known_board.add_info)
        create_board_json(known_board.chip, known_board.board_name, output_path, patch_dict, addtl_extra_flags=known_board.extra_flags, clock_soure=known_board.clock_source)
    pass


if __name__ == '__main__':
    main()
