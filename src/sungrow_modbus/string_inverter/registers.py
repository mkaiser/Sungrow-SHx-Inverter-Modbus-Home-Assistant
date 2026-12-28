"""The SG string inverters' registers: a map of their own, read only.

An SG is a PV inverter with no battery, and Sungrow documents it in a protocol
of its own, the *Communication Protocol of PV Grid-Connected String
Inverters* (V1.1.85, in Chinese; V1.1.58 in English). It shares the
hybrid's identity block and its core PV block, 5000-5035, register for
register; everything past that differs. There is no 13000 block, no battery,
no EMS, and the holding registers mean other things entirely. So the map
lives here rather than as a family in `hybrid_inverter/`, and the 23
registers both protocols share are declared twice, once per protocol, rather
than gated per family.

**Every address here comes from ha-modbus-manager's
`sungrow_sg_dynamic.yaml`** (MIT, TCzerny, commit `4a1e662`), which is built
from V1.1.53. V1.1.54 to V1.1.85 add type codes and fault codes, drop the
utility models (HX, HV) and their registers, and extend the meter block
(5083-5100) and the export limit (holding 5010, 5011, 5015), both documented
for the KTL series before, to the RS, RS-L2 and RT; no other register.
The diagnoses in `device-diagnosis/results/string_inverter/` read its
blocks; a value there is measured only on the models that read it. A
field's docstring says which
models the source says answer it, and the entity layer creates an entity
only for a field that read a value.

**Only the power limitation (holding 5007/5008) is writable**, and the integration
offers it only where a write was watched limiting the output
(`firmware.POWER_LIMITATION_CONFIRMED`); elsewhere it is read, so an owner can
see that a curtailment is set.

From github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant (MIT),
where `doc/architecture.md` records which document or measurement each
register comes from. Keep this line with any copy -- `doc/attribution.md`.
"""

from __future__ import annotations

from modbus_connection.model import Component, gauge, int32, integer, uint32

from ..addresses import reg
from ..clock import SystemClock
from ..model import STRING_INVERTER_CEILING_KWH, energy_counter, meaning

#: The protocol's "unavailable" for an unsigned double word.
_U32 = 0xFFFFFFFF

#: Which SG a device type code names (input 5000), from the source's model
#: table; SG17RT, SG22RT, SG23RT, SG25RT, the RT-P2 models and every code
#: after SG350HX are from Appendix 5 of Sungrow's SG protocol V1.1.58 (where
#: SG80KTL-20 shares SG80KTL's code) and Appendix 1 of V1.1.85 (which names
#: the RT codes also SG..RT-20, 0x2607-0x2609 also SG..RS-CN, and drops the
#: HX and HV utility models, kept here). The codes interleave with
#: nothing in the hybrid's `DEVICE_TYPES`.
MODELS: dict[int, str] = {
    0x2603: "SG3.0RS",
    0x2604: "SG3.6RS",
    0x2605: "SG4.0RS",
    0x2606: "SG5.0RS",
    0x2607: "SG6.0RS",
    0x2608: "SG8.0RS",
    0x2609: "SG10RS",
    0x243D: "SG3.0RT",
    0x243E: "SG4.0RT",
    0x2430: "SG5.0RT",
    0x2431: "SG6.0RT",
    0x243C: "SG7.0RT",
    0x2432: "SG8.0RT",
    0x2433: "SG10RT",
    0x2434: "SG12RT",
    0x2435: "SG15RT",
    0x2436: "SG17RT",
    0x2437: "SG20RT",
    0x2438: "SG22RT",
    0x243B: "SG23RT",
    0x2439: "SG25RT",
    0x244D: "SG3.0RT-P2",
    0x244E: "SG4.0RT-P2",
    0x2440: "SG5.0RT-P2",
    0x2441: "SG6.0RT-P2",
    0x244C: "SG7.0RT-P2",
    0x2442: "SG8.0RT-P2",
    0x2443: "SG10RT-P2",
    0x2444: "SG12RT-P2",
    0x2445: "SG15RT-P2",
    0x2446: "SG17RT-P2",
    0x2447: "SG20RT-P2",
    0x244B: "SG23RT-P2",
    0x2449: "SG25RT-P2",
    0x0026: "SG10KTL",
    0x0029: "SG12KTL",
    0x0028: "SG15KTL",
    0x002A: "SG20KTL",
    0x0027: "SG30KTL",
    0x002D: "SG36KTL",
    0x002F: "SG40KTL",
    0x010F: "SG60KTL",
    0x0138: "SG80KTL",
    0x0141: "SG30KTL-M",
    0x0135: "SG40KTL-M",
    0x011B: "SG50KTL-M",
    0x0131: "SG60KTL-M",
    0x2C10: "SG30CX",
    0x2C00: "SG33CX",
    0x2C01: "SG40CX",
    0x2C02: "SG50CX",
    0x2C22: "SG75CX",
    0x2C12: "SG100CX-JP",  # V1.1.58 also SG100CX; V1.1.85 gives that 0x2C05
    0x2C06: "SG110CX",
    0x2C0C: "SG250HX",
    0x2C26: "SG320HX",
    0x2C27: "SG350HX",
    # The rest of Appendix 5 of V1.1.58.
    0x002C: "SG30KU",
    0x002E: "SG36KU",
    0x0136: "SG60KU",
    0x0070: "SG30KTL-M-V31",
    0x0134: "SG33KTL-M",
    0x0074: "SG36KTL-M",
    0x013D: "SG33K3J",
    0x0137: "SG49K5J",
    0x0072: "SG34KJ",
    0x0073: "LP_P34KSG",
    0x0132: "SG60KU-M",
    0x0147: "SG5KTL-MT",
    0x0148: "SG6KTL-MT",
    0x013F: "SG8KTL-M",
    0x013E: "SG10KTL-M",
    0x2C0F: "SG10KTL-MT",
    0x013C: "SG12KTL-M",
    0x0142: "SG15KTL-M",
    0x0149: "SG17KTL-M",
    0x0143: "SG20KTL-M",
    0x0139: "SG80KTL-M",
    0x014C: "SG111HV",
    0x013B: "SG125HV",
    0x2C03: "SG125HV-20",
    0x2C0A: "SG36CX-US",
    0x2C0B: "SG60CX-US",
    0x2C21: "SG49.5CX-JP",
    0x2C11: "SG250HX-US",
    0x2C13: "SG250HX-IN",
    0x2C15: "SG25CX-SA",
    0x2C1C: "SG125HX",
    0x260D: "SG5.5RS-JP",
    0x2600: "SG2.0RS-S",
    0x2601: "SG2.5RS-S",
    0x2602: "SG3.0RS-S",
    0x260E: "SG9.0RS",
    0x260F: "SG5.0RS-ADA",
    0x2C25: "SG125HX-JP",
    0x2C2D: "SG125CX-P2",
    0x2C40: "SG110CX-P2",
    0x2C3F: "SG75CX-P2",
    0x2C43: "SG285HX",
    0x2C46: "SG333HX",
    0x2C4F: "SG350HX-US",
    0x2C50: "SG320HX-20",
    0x2C51: "SG350HX-20",
    0x2C56: "SG200HX-US",
    0x2C33: "SG25CX-P2",
    0x2C34: "SG30CX-P2",
    0x2C35: "SG33CX-P2",
    0x2C36: "SG36CX-P2",
    0x2C37: "SG40CX-P2",
    0x2C32: "SG50CX-P2",
    0x2612: "SG3.0RS-L",
    0x2613: "SG4.0RS-L",
    0x2614: "SG5.0RS-L",
    0x2615: "SG6.0RS-L",
    0x2611: "SG8.0RS-L",
    0x2616: "SG9.0RS-L",
    0x2617: "SG10RS-L",
    0x2C53: "SG15CX-P2-LV",
    0x2C54: "SG20CX-P2-LV",
    0x2C55: "SG25CX-P2-LV",
    # Appendix 1 of V1.1.85 (Chinese), the codes V1.1.58 lacks.
    0x243A: "SG11RT-20",
    0x2473: "SG10T-CN",
    0x2474: "SG12T-CN",
    0x2475: "SG15T-CN",
    0x2476: "SG17T-CN",
    0x2477: "SG20T-CN",
    0x247B: "SG23T-CN",
    0x2479: "SG25T-CN",
    0x247C: "SG30T-CN",
    0x2497: "SG20T-P2-CN",
    0x2498: "SG23T-P2-CN",
    0x2499: "SG25T-P2-CN",
    0x249A: "SG30T-P2-CN",
    0x249B: "SG33T-P2-CN",
    0x2C05: "SG100CX",
    0x2C23: "SG30CX-P2-CN",
    0x2C2F: "SG33CX-P2-CN",
    0x2C30: "SG36CX-P2-CN",
    0x2C24: "SG40CX-P2-CN",
    0x2C31: "SG50CX-P2-CN",
    0x2C2C: "SG110CX-P2-CN",
    0x2C82: "SG100CX-P2-CN",
    0x2C4A: "SG36CX-P2H-CN",
    0x2C4B: "SG40CX-P2H-CN",
    0x2C4C: "SG50CX-P2H-CN",
    0x2C4D: "SG110CX-P2H-CN",
    0x2C58: "SG150CX-CN-V12",
    0x2C59: "SG150CX-CN-V11",
    0x249C: "SG36CX-P3-CN",
    0x249D: "SG40CX-P3-CN",
    0x249E: "SG50CX-P3-CN",
    0x2C72: "SG40TX",
    0x2C73: "SG50TX",
    0x2C74: "SG60TX",
    0x2C08: "SG136TX",
    0x2488: "SG3.0RT (AU)",
    0x2489: "SG4.0RT (AU)",
    0x247D: "SG5.0RT (AU)",
    0x247E: "SG6.0RT (AU)",
    0x2487: "SG7.0RT (AU)",
    0x247F: "SG8.0RT (AU)",
    0x2480: "SG10RT (AU)",
    0x2481: "SG12RT (AU)",
    0x2482: "SG15RT (AU)",
    0x2483: "SG17RT (AU)",
    0x2484: "SG20RT (AU)",
    0x2486: "SG23RT (AU)",
    0x2485: "SG25RT (AU)",
    0x2C60: "SG50CX-P2-JP",
    0x2C7F: "SG100CX-P2",
    0x2C75: "SG75CX-LV",
    0x2C80: "SG50CX-P2-LV",
    0x2C57: "SG150CX",
    0x2C7C: "SG125CX-P3",
    0x2C89: "SG80CX-P3",
    0x2C8A: "SG110CX-P3",
    0x2C7D: "SG110CX-P3-CN A",
    0x2C7E: "SG110CX-P3-CN",
    0x2C85: "SG100CX-P3-CN A",
    0x2C86: "SG100CX-P3-CN",
    0x0116: "SG50KTL",
    0x2618: "SG3.3RS-L",
    0x2619: "SG4.6RS-L",
    0x261A: "SG7.5RS-L",
    0x2622: "SG3.0RS-L2",
    0x2623: "SG4.0RS-L2",
    0x2624: "SG5.0RS-L2",
    0x2625: "SG6.0RS-L2",
    0x2626: "SG7.5RS-L2",
    0x2627: "SG8.0RS-L2",
    0x2628: "SG10RS-L2",
    0x2629: "SG3.0RS-L2-IN",
    0x262A: "SG3.3RS-L2-IN",
    0x262C: "SG3.0RS-L2-S",
    0x262D: "SG3.3RS-L2-S",
    0x262E: "SG4.0RS-L2-S",
}

#: How many MPP trackers each model has, from the same source's model table
#: (many of its entries marked unverified against a datasheet) and, for the
#: models named above, from the same appendix. Measured on
#: the SG5.0RS only: two trackers answer, and MPPT3 and up read 0 where the
#: protocol promises 0xFFFF, so a value alone cannot say a tracker exists.
MPPT_COUNTS: dict[int, int] = {
    0x2603: 2,  # SG3.0RS
    0x2604: 2,  # SG3.6RS
    0x2605: 2,  # SG4.0RS
    0x2606: 2,  # SG5.0RS
    0x2607: 2,  # SG6.0RS
    0x2608: 3,  # SG8.0RS
    0x2609: 3,  # SG10RS
    0x243D: 2,  # SG3.0RT
    0x243E: 2,  # SG4.0RT
    0x2430: 2,  # SG5.0RT
    0x2431: 2,  # SG6.0RT
    0x243C: 2,  # SG7.0RT
    0x2432: 2,  # SG8.0RT
    0x2433: 2,  # SG10RT
    0x2434: 2,  # SG12RT
    0x2435: 2,  # SG15RT
    0x2436: 2,  # SG17RT
    0x2437: 2,  # SG20RT
    0x2438: 2,  # SG22RT
    0x243B: 2,  # SG23RT
    0x2439: 2,  # SG25RT
    0x244D: 2,  # SG3.0RT-P2
    0x244E: 2,  # SG4.0RT-P2
    0x2440: 2,  # SG5.0RT-P2
    0x2441: 2,  # SG6.0RT-P2
    0x244C: 2,  # SG7.0RT-P2
    0x2442: 2,  # SG8.0RT-P2
    0x2443: 2,  # SG10RT-P2
    0x2444: 2,  # SG12RT-P2
    0x2445: 2,  # SG15RT-P2
    0x2446: 2,  # SG17RT-P2
    0x2447: 2,  # SG20RT-P2
    0x244B: 2,  # SG23RT-P2
    0x2449: 2,  # SG25RT-P2
    0x0026: 2,  # SG10KTL
    0x0029: 2,  # SG12KTL
    0x0028: 2,  # SG15KTL
    0x002A: 2,  # SG20KTL
    0x0027: 2,  # SG30KTL
    0x002D: 2,  # SG36KTL
    0x002F: 2,  # SG40KTL
    0x010F: 1,  # SG60KTL
    0x0138: 1,  # SG80KTL
    0x0141: 3,  # SG30KTL-M
    0x0135: 3,  # SG40KTL-M
    0x011B: 4,  # SG50KTL-M
    0x0131: 4,  # SG60KTL-M
    0x2C10: 3,  # SG30CX
    0x2C00: 3,  # SG33CX
    0x2C01: 4,  # SG40CX
    0x2C02: 5,  # SG50CX
    0x2C22: 9,  # SG75CX
    0x2C12: 12,  # SG100CX-JP
    0x2C06: 9,  # SG110CX
    0x2C0C: 12,  # SG250HX
    0x2C26: 12,  # SG320HX
    0x2C27: 12,  # SG350HX
    # The rest of Appendix 5 of V1.1.58, capped at the 12 trackers mapped.
    0x002C: 2,  # SG30KU
    0x002E: 2,  # SG36KU
    0x0136: 1,  # SG60KU
    0x0070: 3,  # SG30KTL-M-V31
    0x0134: 3,  # SG33KTL-M
    0x0074: 3,  # SG36KTL-M
    0x013D: 3,  # SG33K3J
    0x0137: 4,  # SG49K5J
    0x0072: 2,  # SG34KJ
    0x0073: 1,  # LP_P34KSG
    0x0132: 4,  # SG60KU-M
    0x0147: 2,  # SG5KTL-MT
    0x0148: 2,  # SG6KTL-MT
    0x013F: 2,  # SG8KTL-M
    0x013E: 2,  # SG10KTL-M
    0x2C0F: 2,  # SG10KTL-MT
    0x013C: 2,  # SG12KTL-M
    0x0142: 2,  # SG15KTL-M
    0x0149: 2,  # SG17KTL-M
    0x0143: 2,  # SG20KTL-M
    0x0139: 4,  # SG80KTL-M
    0x014C: 1,  # SG111HV
    0x013B: 1,  # SG125HV
    0x2C03: 1,  # SG125HV-20
    0x2C0A: 3,  # SG36CX-US
    0x2C0B: 5,  # SG60CX-US
    0x2C21: 6,  # SG49.5CX-JP
    0x2C11: 12,  # SG250HX-US
    0x2C13: 12,  # SG250HX-IN
    0x2C15: 3,  # SG25CX-SA
    0x2C1C: 6,  # SG125HX
    0x260D: 3,  # SG5.5RS-JP
    0x2600: 1,  # SG2.0RS-S
    0x2601: 1,  # SG2.5RS-S
    0x2602: 1,  # SG3.0RS-S
    0x260E: 3,  # SG9.0RS
    0x260F: 3,  # SG5.0RS-ADA
    0x2C25: 12,  # SG125HX-JP
    0x2C2D: 12,  # SG125CX-P2
    0x2C40: 12,  # SG110CX-P2
    0x2C3F: 8,  # SG75CX-P2
    0x2C43: 12,  # SG285HX
    0x2C46: 12,  # SG333HX
    0x2C4F: 12,  # SG350HX-US
    0x2C50: 6,  # SG320HX-20
    0x2C51: 6,  # SG350HX-20
    0x2C56: 12,  # SG200HX-US
    0x2C33: 3,  # SG25CX-P2
    0x2C34: 3,  # SG30CX-P2
    0x2C35: 3,  # SG33CX-P2
    0x2C36: 4,  # SG36CX-P2
    0x2C37: 4,  # SG40CX-P2
    0x2C32: 4,  # SG50CX-P2
    0x2612: 1,  # SG3.0RS-L
    0x2613: 2,  # SG4.0RS-L
    0x2614: 2,  # SG5.0RS-L
    0x2615: 2,  # SG6.0RS-L
    0x2611: 2,  # SG8.0RS-L
    0x2616: 3,  # SG9.0RS-L
    0x2617: 3,  # SG10RS-L
    0x2C53: 2,  # SG15CX-P2-LV
    0x2C54: 3,  # SG20CX-P2-LV
    0x2C55: 3,  # SG25CX-P2-LV
    # Appendix 1 of V1.1.85, the same.
    0x243A: 2,  # SG11RT-20
    0x2473: 2,  # SG10T-CN
    0x2474: 2,  # SG12T-CN
    0x2475: 2,  # SG15T-CN
    0x2476: 2,  # SG17T-CN
    0x2477: 2,  # SG20T-CN
    0x247B: 2,  # SG23T-CN
    0x2479: 2,  # SG25T-CN
    0x247C: 2,  # SG30T-CN
    0x2497: 2,  # SG20T-P2-CN
    0x2498: 2,  # SG23T-P2-CN
    0x2499: 2,  # SG25T-P2-CN
    0x249A: 3,  # SG30T-P2-CN
    0x249B: 3,  # SG33T-P2-CN
    0x2C05: 9,  # SG100CX
    0x2C23: 3,  # SG30CX-P2-CN
    0x2C2F: 3,  # SG33CX-P2-CN
    0x2C30: 3,  # SG36CX-P2-CN
    0x2C24: 3,  # SG40CX-P2-CN
    0x2C31: 4,  # SG50CX-P2-CN
    0x2C2C: 9,  # SG110CX-P2-CN
    0x2C82: 9,  # SG100CX-P2-CN
    0x2C4A: 3,  # SG36CX-P2H-CN
    0x2C4B: 3,  # SG40CX-P2H-CN
    0x2C4C: 4,  # SG50CX-P2H-CN
    0x2C4D: 9,  # SG110CX-P2H-CN
    0x2C58: 7,  # SG150CX-CN-V12
    0x2C59: 7,  # SG150CX-CN-V11
    0x249C: 4,  # SG36CX-P3-CN
    0x249D: 4,  # SG40CX-P3-CN
    0x249E: 4,  # SG50CX-P3-CN
    0x2C72: 6,  # SG40TX
    0x2C73: 6,  # SG50TX
    0x2C74: 6,  # SG60TX
    0x2C08: 12,  # SG136TX
    0x2488: 2,  # SG3.0RT (AU)
    0x2489: 2,  # SG4.0RT (AU)
    0x247D: 2,  # SG5.0RT (AU)
    0x247E: 2,  # SG6.0RT (AU)
    0x2487: 2,  # SG7.0RT (AU)
    0x247F: 2,  # SG8.0RT (AU)
    0x2480: 2,  # SG10RT (AU)
    0x2481: 2,  # SG12RT (AU)
    0x2482: 2,  # SG15RT (AU)
    0x2483: 2,  # SG17RT (AU)
    0x2484: 2,  # SG20RT (AU)
    0x2486: 2,  # SG23RT (AU)
    0x2485: 2,  # SG25RT (AU)
    0x2C60: 4,  # SG50CX-P2-JP
    0x2C7F: 12,  # SG100CX-P2
    0x2C75: 7,  # SG75CX-LV
    0x2C80: 8,  # SG50CX-P2-LV
    0x2C57: 7,  # SG150CX
    0x2C7C: 10,  # SG125CX-P3
    0x2C89: 10,  # SG80CX-P3
    0x2C8A: 10,  # SG110CX-P3
    0x2C7D: 8,  # SG110CX-P3-CN A
    0x2C7E: 8,  # SG110CX-P3-CN
    0x2C85: 8,  # SG100CX-P3-CN A
    0x2C86: 8,  # SG100CX-P3-CN
    0x0116: 3,  # SG50KTL
    0x2618: 1,  # SG3.3RS-L
    0x2619: 2,  # SG4.6RS-L
    0x261A: 2,  # SG7.5RS-L
    0x2622: 1,  # SG3.0RS-L2
    0x2623: 2,  # SG4.0RS-L2
    0x2624: 2,  # SG5.0RS-L2
    0x2625: 2,  # SG6.0RS-L2
    0x2626: 3,  # SG7.5RS-L2
    0x2627: 3,  # SG8.0RS-L2
    0x2628: 3,  # SG10RS-L2
    0x2629: 1,  # SG3.0RS-L2-IN
    0x262A: 1,  # SG3.3RS-L2-IN
    0x262C: 1,  # SG3.0RS-L2-S
    0x262D: 1,  # SG3.3RS-L2-S
    0x262E: 1,  # SG4.0RS-L2-S
}

#: What input 5038, the work state, says. Codes, not bits.
WORK_STATES: dict[int, str] = {
    0x0000: "run",
    0x8000: "stop",
    0x1300: "key stop",
    0x1500: "emergency stop",
    0x1400: "standby",
    0x1200: "initial standby",
    0x1600: "starting",
    0x9100: "alarm run",
    0x8100: "derating run",
    0x8200: "dispatch run",
    0x5500: "fault",
    0x2500: "communicate fault",
    0x1111: "uninitialized",
}

#: The work states that mean the inverter is not producing because of a fault.
FAULT_STATES = frozenset({"fault", "communicate fault"})

#: The power limitation switch, holding 5007.
SWITCH: dict[int, str] = {0xAA: "on", 0x55: "off"}

#: What switches the power limitation on.
LIMITATION_ON = 0xAA

#: Start/Stop, holding 5006 (SG protocol V1.1.58, parameter 7). Every SG
#: diagnosis reads 0xCF, a Standby at night included: the word is the last
#: command, not the work state (input 5038 is that).
START_STOP: dict[int, str] = {0xCF: "start", 0xCE: "stop"}


def model_for(device_type_code: int | None) -> str | None:
    """Return the SG model a type code names, or None for anything else."""
    if device_type_code is None:
        return None
    return MODELS.get(device_type_code)


def is_string_inverter(device_type_code: int | None) -> bool:
    """Whether input 5000 names an SG, so the hybrid map does not apply."""
    return model_for(device_type_code) is not None


def _tracker_power(number: int) -> property:
    """Return a property: one tracker's voltage times its current, in W.

    No SG register reports a tracker's power, so it is computed, as the
    hybrid's `Derived.mppt1_power` is. None where either reading is missing.
    """

    def power(self: Component) -> float | None:
        voltage = getattr(self, f"mppt{number}_voltage")
        current = getattr(self, f"mppt{number}_current")
        if voltage is None or current is None:
            return None
        return float(voltage) * float(current)

    return property(power, doc=f"MPPT{number} voltage times its current, in W.")


class SgRealtime(Component):
    """PV, AC and state, input 5003-5038, in one read. Realtime tier.

    The block the hybrid also has, up to 5035, then the SG's own grid
    frequency and work state.
    """

    register_space = "input"

    daily_pv_generation = gauge(reg(5003), 0.1, signed=False, nan=65535, unit="kWh")
    """Energy generated today."""

    total_pv_generation = energy_counter(
        reg(5004),
        scale=1,
        word_order="little",
        unit="kWh",
        ceiling=STRING_INVERTER_CEILING_KWH,
    )
    """Energy generated, lifetime, in whole kWh."""

    total_running_time = uint32(reg(5006), word_order="little", nan=_U32, unit="h")
    """Hours run, lifetime."""

    inverter_temperature = gauge(reg(5008), 0.1, signed=True, nan=32767, unit="°C")
    """Internal temperature."""

    total_apparent_power = uint32(reg(5009), word_order="little", nan=_U32, unit="VA")
    """Apparent power. The source gives it for RT, KTL and CX, not RS."""

    mppt1_voltage = gauge(reg(5011), 0.1, signed=False, nan=65535, unit="V")
    """MPPT1 voltage."""
    mppt1_current = gauge(reg(5012), 0.1, signed=False, nan=65535, unit="A")
    """MPPT1 current."""
    mppt2_voltage = gauge(reg(5013), 0.1, signed=False, nan=65535, unit="V")
    """MPPT2 voltage."""
    mppt2_current = gauge(reg(5014), 0.1, signed=False, nan=65535, unit="A")
    """MPPT2 current."""
    mppt3_voltage = gauge(reg(5015), 0.1, signed=False, nan=65535, unit="V")
    """MPPT3 voltage; only models with three trackers."""
    mppt3_current = gauge(reg(5016), 0.1, signed=False, nan=65535, unit="A")
    """MPPT3 current."""

    mppt1_power = _tracker_power(1)
    mppt2_power = _tracker_power(2)
    mppt3_power = _tracker_power(3)

    total_dc_power = uint32(reg(5017), word_order="little", nan=_U32, unit="W")
    """Total DC power."""

    phase_a_voltage = gauge(reg(5019), 0.1, signed=False, nan=65535, unit="V")
    """Phase A voltage, or the single phase's."""
    phase_b_voltage = gauge(reg(5020), 0.1, signed=False, nan=65535, unit="V")
    """Phase B voltage; three-phase models."""
    phase_c_voltage = gauge(reg(5021), 0.1, signed=False, nan=65535, unit="V")
    """Phase C voltage; three-phase models."""
    phase_a_current = gauge(reg(5022), 0.1, signed=False, nan=65535, unit="A")
    """Phase A current, or the single phase's."""
    phase_b_current = gauge(reg(5023), 0.1, signed=False, nan=65535, unit="A")
    """Phase B current; three-phase models."""
    phase_c_current = gauge(reg(5024), 0.1, signed=False, nan=65535, unit="A")
    """Phase C current; three-phase models."""

    total_active_power = uint32(reg(5031), word_order="little", nan=_U32, unit="W")
    """AC output power."""

    reactive_power = int32(reg(5033), word_order="little", nan=2147483647, unit="var")
    """Reactive power."""

    power_factor = gauge(reg(5035), 0.001, signed=True, nan=32767)
    """Power factor, -1 to 1."""

    grid_frequency = gauge(reg(5036), 0.1, signed=False, nan=65535, unit="Hz")
    """Grid frequency."""

    work_state_raw = integer(reg(5038), signed=False)
    """Work state as a code; `work_state` is what it means."""

    @property
    def work_state(self) -> str | None:
        """What the work state code means, from `WORK_STATES`."""
        return meaning(WORK_STATES, self.work_state_raw)

    @property
    def fault_reported(self) -> bool | None:
        """Whether the work state is a fault, or None where it did not read.

        `fault` and `communicate fault` only: `alarm run` still runs. A code
        the table does not name is no evidence either way, so None.
        """
        state = self.work_state
        return None if state is None else state in FAULT_STATES


class SgMeter(Component):
    """Meter, load and grid energy, input 5083-5104. Fast tier.

    V1.1.53 and V1.1.58 document this block for the KTL series; V1.1.85
    documents it for the SG2.0-10RS, RS-L2, SG3.0-25RT and RT-P2 too, only
    where a smart meter is wired to the inverter, and not through a
    Logger1000. Its own component so a model that refuses it costs only
    itself.
    """

    register_space = "input"

    meter_active_power = int32(reg(5083), word_order="little", nan=2147483647, unit="W")
    """Power at the meter; positive is export, as on the hybrids' 5601."""

    meter_phase_a_power = int32(
        reg(5085), word_order="little", nan=2147483647, unit="W"
    )
    """Meter phase A power. KTL only, by the source."""
    meter_phase_b_power = int32(
        reg(5087), word_order="little", nan=2147483647, unit="W"
    )
    """Meter phase B power. KTL only, by the source."""
    meter_phase_c_power = int32(
        reg(5089), word_order="little", nan=2147483647, unit="W"
    )
    """Meter phase C power. KTL only, by the source."""

    load_power = int32(reg(5091), word_order="little", nan=2147483647, unit="W")
    """What the house draws. KTL only, by the source."""

    daily_exported_energy = energy_counter(
        reg(5093),
        scale=0.1,
        word_order="little",
        unit="kWh",
        ceiling=STRING_INVERTER_CEILING_KWH,
    )
    """Exported today. KTL only, by the source."""
    total_exported_energy = energy_counter(
        reg(5095),
        scale=0.1,
        word_order="little",
        unit="kWh",
        ceiling=STRING_INVERTER_CEILING_KWH,
    )
    """Exported, lifetime. KTL and RS, by the source."""
    daily_imported_energy = energy_counter(
        reg(5097),
        scale=0.1,
        word_order="little",
        unit="kWh",
        ceiling=STRING_INVERTER_CEILING_KWH,
    )
    """Imported today. KTL only, by the source."""
    total_imported_energy = energy_counter(
        reg(5099),
        scale=0.1,
        word_order="little",
        unit="kWh",
        ceiling=STRING_INVERTER_CEILING_KWH,
    )
    """Imported, lifetime. KTL and RS, by the source."""
    daily_direct_energy_consumption = energy_counter(
        reg(5101),
        scale=0.1,
        word_order="little",
        unit="kWh",
        ceiling=STRING_INVERTER_CEILING_KWH,
    )
    """PV used directly today. KTL only, by the source."""
    total_direct_energy_consumption = energy_counter(
        reg(5103),
        scale=1,
        word_order="little",
        unit="kWh",
        ceiling=STRING_INVERTER_CEILING_KWH,
    )
    """PV used directly, lifetime, in whole kWh. KTL only, by the source."""


class SgTrackers(Component):
    """Daily running time, MPPT4-12 and the month's yield, input 5113-5137.

    Medium tier. The trackers past three exist on the larger models only; the
    source says they read 0xFFFF elsewhere, and an SG5.0RS reads them as 0.
    """

    register_space = "input"

    daily_running_time = integer(reg(5113), signed=False, nan=65535, unit="min")
    """Minutes run today."""

    mppt4_voltage = gauge(reg(5115), 0.1, signed=False, nan=65535, unit="V")
    """MPPT4 voltage."""
    mppt4_current = gauge(reg(5116), 0.1, signed=False, nan=65535, unit="A")
    """MPPT4 current."""
    mppt5_voltage = gauge(reg(5117), 0.1, signed=False, nan=65535, unit="V")
    """MPPT5 voltage."""
    mppt5_current = gauge(reg(5118), 0.1, signed=False, nan=65535, unit="A")
    """MPPT5 current."""
    mppt6_voltage = gauge(reg(5119), 0.1, signed=False, nan=65535, unit="V")
    """MPPT6 voltage."""
    mppt6_current = gauge(reg(5120), 0.1, signed=False, nan=65535, unit="A")
    """MPPT6 current."""
    mppt7_voltage = gauge(reg(5121), 0.1, signed=False, nan=65535, unit="V")
    """MPPT7 voltage."""
    mppt7_current = gauge(reg(5122), 0.1, signed=False, nan=65535, unit="A")
    """MPPT7 current."""
    mppt8_voltage = gauge(reg(5123), 0.1, signed=False, nan=65535, unit="V")
    """MPPT8 voltage."""
    mppt8_current = gauge(reg(5124), 0.1, signed=False, nan=65535, unit="A")
    """MPPT8 current."""

    mppt4_power = _tracker_power(4)
    mppt5_power = _tracker_power(5)
    mppt6_power = _tracker_power(6)
    mppt7_power = _tracker_power(7)
    mppt8_power = _tracker_power(8)

    monthly_pv_generation = energy_counter(
        reg(5128),
        scale=0.1,
        word_order="little",
        unit="kWh",
        ceiling=STRING_INVERTER_CEILING_KWH,
    )
    """Energy generated this month."""

    mppt9_voltage = gauge(reg(5130), 0.1, signed=False, nan=65535, unit="V")
    """MPPT9 voltage."""
    mppt9_current = gauge(reg(5131), 0.1, signed=False, nan=65535, unit="A")
    """MPPT9 current."""
    mppt10_voltage = gauge(reg(5132), 0.1, signed=False, nan=65535, unit="V")
    """MPPT10 voltage."""
    mppt10_current = gauge(reg(5133), 0.1, signed=False, nan=65535, unit="A")
    """MPPT10 current."""
    mppt11_voltage = gauge(reg(5134), 0.1, signed=False, nan=65535, unit="V")
    """MPPT11 voltage."""
    mppt11_current = gauge(reg(5135), 0.1, signed=False, nan=65535, unit="A")
    """MPPT11 current."""
    mppt12_voltage = gauge(reg(5136), 0.1, signed=False, nan=65535, unit="V")
    """MPPT12 voltage."""
    mppt12_current = gauge(reg(5137), 0.1, signed=False, nan=65535, unit="A")
    """MPPT12 current."""

    mppt9_power = _tracker_power(9)
    mppt10_power = _tracker_power(10)
    mppt11_power = _tracker_power(11)
    mppt12_power = _tracker_power(12)


class SgPrecision(Component):
    """The high-resolution yield, insulation and bus, input 5144-5151. Slowest tier."""

    register_space = "input"

    total_pv_generation_precise = energy_counter(
        reg(5144),
        scale=0.1,
        word_order="little",
        unit="kWh",
        ceiling=STRING_INVERTER_CEILING_KWH,
    )
    """Energy generated, lifetime, in tenths of a kWh: `total_pv_generation`
    finer, which is the one to feed the Energy dashboard where it answers."""

    negative_voltage_to_ground = gauge(reg(5146), 0.1, signed=True, nan=32767, unit="V")
    """Negative pole to ground."""

    bus_voltage = gauge(reg(5147), 0.1, signed=False, nan=65535, unit="V")
    """DC bus voltage."""

    grid_frequency_precise = gauge(reg(5148), 0.01, signed=False, nan=65535, unit="Hz")
    """Grid frequency in hundredths."""


class SgPowerLimit(Component):
    """Start/stop and the power limitation as set, holding 5006-5008.

    Slowest tier. Written only by `SungrowStringInverter`'s power limit control.
    """

    register_space = "holding"

    start_stop_raw = integer(reg(5006), signed=False)
    """0xCF start, 0xCE stop: the last command, not the work state."""

    power_limitation_raw = integer(reg(5007), signed=False, writable=True)
    """0xAA on, 0x55 off; `power_limitation` is what it means."""

    power_limitation_setting = gauge(
        reg(5008), 0.1, signed=False, nan=65535, unit="%", writable=True
    )
    """The limit, as a share of rated power.

    Reset to 110 % while the switch is off, by evcc's account, so a writer
    sets the switch first (`.wiki/raw/cross-reference-evcc.md`).
    """

    @property
    def power_limitation(self) -> str | None:
        """Whether the inverter is limiting its output."""
        return meaning(SWITCH, self.power_limitation_raw)

    @property
    def start_stop(self) -> str | None:
        """The last start or stop command the inverter holds."""
        return meaning(START_STOP, self.start_stop_raw)


class SgExportLimit(Component):
    """The export limitation as set, holding 5010, 5011 and 5015. Read only.

    Not in `COMPONENTS`: nothing polls it and no entity shows it until an
    interactive diagnosis step (`interactive_diagnosis.py`) has settled the
    unit of 5011, on which Sungrow's documents disagree (devices-wanted
    item 15).
    """

    register_space = "holding"

    export_limitation_raw = integer(reg(5010), signed=False, nan=65535)
    """0xAA on, 0x55 off, as V1.1.58 documents for some models."""

    export_limit_raw = integer(reg(5011), signed=False, nan=65535)
    """The limit's value, its unit unknown: 0.01 kW in V1.1.85, none in V1.1.58."""

    export_limit_ratio = gauge(reg(5015), 0.1, signed=False, nan=65535, unit="%")
    """The limit as a share, "Country set to Europe Area" in V1.1.58."""


#: Every component, by the attribute a device holds it under.
COMPONENTS: dict[str, type[Component]] = {
    "sg_realtime": SgRealtime,
    "sg_meter": SgMeter,
    "sg_trackers": SgTrackers,
    "sg_precision": SgPrecision,
    "sg_power_limit": SgPowerLimit,
    # The inverter's clock, read only here: an SG's was never written.
    "sg_clock": SystemClock,
}
