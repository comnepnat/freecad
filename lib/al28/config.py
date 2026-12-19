"""Parameters for the Ø28 mm aluminium profile pipe system (Leanway / Logiform AJ series).

Sources: Logiform/Leanway catalogue images (logiform.com.vn) for AJA-01, AJA-04, AJA-08,
AJA-08A, AJA-09, AJA-13, AJA-13B, AJA-45R/L sets and the "ALUMINIUM PIPE" table.
Dimensions not printed in the catalogue (groove shape, bolt position, coring) are
engineering estimates and are marked "est." below.
"""

from dataclasses import dataclass, field
from typing import Dict, Tuple


AL_DENSITY_G_PER_MM3 = 2.70e-3  # 6063 extrusion / ADC12 die-cast (≈2.70–2.74)


@dataclass(frozen=True)
class PipeSpec:
    """Catalogue data for one Ø28 aluminium pipe profile."""

    code: str
    wall: float  # nominal wall thickness (mm)
    catalog_g_per_m: float
    kind: str  # "asp" (plain grooved), "acp" (internal teeth), "slot" (T-slot + cross web)
    description: str


PIPE_SPECS: Dict[str, PipeSpec] = {
    "ASP-1120": PipeSpec("ASP-1120", 1.2, 347.0, "asp", "Ống nhôm Ø28, dày 1.2 mm (loại nhẹ)"),
    "ASP-1200": PipeSpec("ASP-1200", 2.0, 415.0, "asp", "Ống nhôm Ø28, dày 2.0 mm"),
    "ASP-1280": PipeSpec("ASP-1280", 2.8, 476.0, "asp", "Ống nhôm Ø28, dày 2.8 mm (loại nặng)"),
    "ACP-1120": PipeSpec("ACP-1120", 1.2, 720.0, "acp", "Ống nhôm Ø28 dày 1.2 mm, gân răng trong"),
    "AJ-3143": PipeSpec("AJ-3143", 1.5, 468.0, "slot", "Ống nhôm định hình Ø28 có rãnh T + vách chữ thập"),
}


@dataclass
class Al28Config:
    """Shared geometry of the Ø28 aluminium pipe and AJ die-cast joints.

    Datum convention (same idea as the steel HJ library):
      - Origin (0, 0, 0) = intersection of the pipe centre lines.
      - Through pipe runs along Z; branch pipes lie in the XZ plane.
      - Joint halves split on the XZ plane (y = 0); the clamping bolt runs along Y.
    """

    # Pipe outer profile
    pipe_od: float = 28.0
    groove_angles_deg: Tuple[float, ...] = (45.0, 135.0, 225.0, 315.0)
    groove_open: float = 5.0  # est. groove width at the Ø28 surface
    groove_bottom: float = 2.4  # est. groove width at the bottom
    groove_depth: float = 1.4  # est. radial groove depth

    # Joint body (catalogue: Ø33 outer, Ø28 bore, 23 mm sleeve, pipe stop 29.3 mm)
    joint_od: float = 33.0
    sleeve_len: float = 23.0
    pipe_stop: float = 29.3
    fit_clearance: float = 0.10  # radial clearance pipe ↔ joint
    split_gap: float = 1.0  # total gap between the two halves before tightening (est.)

    # Fastener seats (est.)
    bolt_hole_d: float = 6.6
    hex_pocket_af: float = 10.2  # fits ISO 4032 M6 nut (s = 10) and Ø10 socket head
    bolt_offset: float = 21.5  # bolt axis distance from through-pipe axis (AJ-01, AJ-04, AJ-09)
    dimple_d: float = 3.0  # small locating hole on the sleeve

    # AJ-09 double branch spacing (catalogue overall height 68 → c-c 35)
    aj09_pitch: float = 35.0

    density: float = AL_DENSITY_G_PER_MM3
    extra: Dict[str, float] = field(default_factory=dict)

    @property
    def pipe_r(self) -> float:
        return self.pipe_od / 2.0

    @property
    def r_out(self) -> float:
        return self.joint_od / 2.0

    @property
    def g2(self) -> float:
        return self.split_gap / 2.0

    @property
    def sleeve_end(self) -> float:
        return self.pipe_stop + self.sleeve_len
