from __future__ import annotations

from itertools import pairwise
from math import hypot
from pathlib import Path
from typing import Annotated, Any, Self

from pydantic import BaseModel, ConfigDict, Field, PositiveFloat, PositiveInt, ValidationError, model_validator

from .generator import ExplorerInputError


_Coordinate = Annotated[float, Field(ge=0)]
_Point = tuple[_Coordinate, _Coordinate]
_Polyline = Annotated[list[_Point], Field(min_length=2)]


class _GardenGeometry(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="forbid")


class _GardenZone(_GardenGeometry):
    x: _Coordinate
    y: _Coordinate
    width: PositiveFloat
    height: PositiveFloat
    tint: Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}$")]


class _GardenRoute(_GardenGeometry):
    points: _Polyline
    label: _Point
    wrap: PositiveInt | None = None
    font_size: PositiveInt | None = None

    @model_validator(mode="after")
    def validate_label_anchor(self) -> Self:
        x, y = self.label
        tolerance = 0.01  # The approved coordinates are rounded to .001 board units.
        for (x0, y0), (x1, y1) in pairwise(self.points):
            length = hypot(x1 - x0, y1 - y0)
            if not length:
                continue
            ux, uy = (x1 - x0) / length, (y1 - y0) / length
            along = (x - x0) * ux + (y - y0) * uy
            distance = abs((x - x0) * uy - (y - y0) * ux)
            if -tolerance <= along <= length + tolerance and distance <= tolerance:
                return self
        raise ValueError("label must lie on its relationship route")


class _GardenTrunk(_GardenGeometry):
    points: _Polyline
    relationships: Annotated[list[str], Field(min_length=2)]


class _GardenLayout(_GardenGeometry):
    size: tuple[PositiveFloat, PositiveFloat]
    zones: list[_GardenZone] = Field(default_factory=list)
    nodes: list[tuple[str, _Point]] = Field(default_factory=list)
    routes: list[tuple[str, _GardenRoute]] = Field(default_factory=list)
    trunks: list[_GardenTrunk] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_board_extents(self) -> Self:
        width, height = self.size
        geometry = [
            *((node_id, [position]) for node_id, position in self.nodes),
            *((relation_id, [route.label, *route.points]) for relation_id, route in self.routes),
            *(("shared trunk", trunk.points) for trunk in self.trunks),
            *(("zone", [(zone.x + zone.width, zone.y + zone.height)]) for zone in self.zones),
        ]
        for name, points in geometry:
            if any(x > width or y > height for x, y in points):
                raise ValueError(f"{name} geometry lies outside the declared garden size")
        return self


def load_garden_layout(path: Path) -> dict[str, Any]:
    """Validate optional project layout for a generated Explorer page."""
    if not path.is_file():
        return {}
    try:
        layout = _GardenLayout.model_validate_json(path.read_text(encoding="utf-8"), strict=True)
    except ValidationError as error:
        raise ExplorerInputError(f"{path.name}: {error}") from error
    return layout.model_dump(mode="json", exclude_unset=True, exclude_none=True)
