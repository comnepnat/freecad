"""Configuration and engineering datum parameters for 28 mm lean-pipe joints."""

from dataclasses import dataclass
import math
import os


@dataclass
class LeanPipeConfig:
    """Parametric dimensions for 28 mm lean-pipe HJ-series metal joints.

    Datum convention:
      - Origin (0, 0, 0) is the intersection of the 3 orthogonal pipe centerlines.
      - Vertical through-pipe runs along Z-axis.
      - Horizontal branch pipes run along +X and +Y starting at pipe_stop_x (35 mm).
    """

    pipe_od: float = 28.0
    pipe_wall: float = 1.0  # Logiform LP-1100 (1.0t); LP-1140 = 1.4t, LP-1200 = 2.0t
    wall_thickness: float = 2.5  # stamped steel; gives Ø33 joint OD as in Logiform catalogue
    arm_length: float = 65.0
    insertion_depth: float = 30.0
    split_gap: float = 2.4
    neck_outer_y: float = 9.0
    bolt_x: float = 22.0
    bolt_hole_d: float = 6.5
    flare_angle_deg: float = 60.0
    flare_blend_r: float = 1.5
    reinforce_hole_d: float = 4.2
    reinforce_hole_x: float = 50.0
    include_reinforce_holes: bool = True
    steel_density_g_per_mm3: float = 7.85e-3

    @classmethod
    def from_env(cls) -> "LeanPipeConfig":
        """Create config with optional WALL_THICKNESS, PIPE_OD and PIPE_WALL env overrides."""
        kwargs = {}
        if os.environ.get("WALL_THICKNESS"):
            kwargs["wall_thickness"] = float(os.environ["WALL_THICKNESS"])
        if os.environ.get("PIPE_OD"):
            kwargs["pipe_od"] = float(os.environ["PIPE_OD"])
        if os.environ.get("PIPE_WALL"):
            kwargs["pipe_wall"] = float(os.environ["PIPE_WALL"])
        return cls(**kwargs)

    @property
    def pipe_r(self) -> float:
        return self.pipe_od / 2.0

    @property
    def r_out(self) -> float:
        return self.pipe_r + self.wall_thickness

    @property
    def pipe_stop_x(self) -> float:
        return self.arm_length - self.insertion_depth

    @property
    def collar_height(self) -> float:
        return 2.0 * self.r_out

    @property
    def split_half(self) -> float:
        return self.split_gap / 2.0

    @property
    def neck_inner_y(self) -> float:
        return self.neck_outer_y - self.wall_thickness

    @property
    def flare_x_out_top(self) -> float:
        half_rad = math.radians(self.flare_angle_deg / 2.0)
        return self.pipe_stop_x - self.wall_thickness * math.tan(half_rad)

    @property
    def flare_x_out_bot(self) -> float:
        ang_rad = math.radians(self.flare_angle_deg)
        return self.flare_x_out_top - (self.r_out - self.neck_outer_y) / math.tan(ang_rad)

    @property
    def flare_x_in_bot(self) -> float:
        half_rad = math.radians(self.flare_angle_deg / 2.0)
        return self.flare_x_out_bot + self.wall_thickness * math.tan(half_rad)
