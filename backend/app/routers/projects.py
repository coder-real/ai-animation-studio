"""Project CRUD with durable SQLite persistence (blueprint §6, M1 task 12)."""

from __future__ import annotations

import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query

from ..connectors import catalog_entry
from ..db import utcnow
from ..deps import get_bus, get_db, get_layout
from ..events import record_activity
from ..schemas import Project, ProjectCreate, ProjectUpdate

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _to_project(row) -> Project:
    return Project(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        animation_style=row["animation_style"],
        target_audience=row["target_audience"],
        aspect_ratio=row["aspect_ratio"],
        resolution=row["resolution"],
        frame_rate=row["frame_rate"],
        default_video_provider=row["default_video_provider"],
        production_rules=json.loads(row["production_rules"]),
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        archived_at=row["archived_at"],
    )


def _fetch(db, project_id: str):
    row = db.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return row


def _validate_provider(provider_type: str | None) -> None:
    if provider_type is None:
        return
    entry = catalog_entry(provider_type)
    if entry is None or entry["category"] != "video":
        raise HTTPException(
            status_code=422,
            detail=f"'{provider_type}' is not a known video provider in the catalog.",
        )


@router.post("", response_model=Project, status_code=201)
def create_project(payload: ProjectCreate, db=Depends(get_db), layout=Depends(get_layout), bus=Depends(get_bus)) -> Project:
    _validate_provider(payload.default_video_provider)
    project_id = uuid.uuid4().hex
    now = utcnow()
    with db:
        db.execute(
            "INSERT INTO projects (id, title, description, animation_style, target_audience,"
            " aspect_ratio, resolution, frame_rate, default_video_provider, production_rules,"
            " created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                project_id, payload.title, payload.description, payload.animation_style,
                payload.target_audience, payload.aspect_ratio, payload.resolution,
                payload.frame_rate, payload.default_video_provider,
                json.dumps(payload.production_rules), now, now,
            ),
        )
    record_activity(
        layout, bus,
        component="projects", event_type="project_created",
        message=f"Project '{payload.title}' created.",
        details={"title": payload.title}, project_id=project_id,
    )
    return _to_project(_fetch(db, project_id))


@router.get("", response_model=list[Project])
def list_projects(
    include_archived: bool = Query(default=False),
    db=Depends(get_db),
) -> list[Project]:
    sql = "SELECT * FROM projects"
    if not include_archived:
        sql += " WHERE archived_at IS NULL"
    sql += " ORDER BY created_at DESC"
    return [_to_project(row) for row in db.execute(sql).fetchall()]


@router.get("/{project_id}", response_model=Project)
def get_project(project_id: str, db=Depends(get_db)) -> Project:
    return _to_project(_fetch(db, project_id))


@router.patch("/{project_id}", response_model=Project)
def update_project(
    project_id: str,
    payload: ProjectUpdate,
    db=Depends(get_db),
    layout=Depends(get_layout),
    bus=Depends(get_bus),
) -> Project:
    _fetch(db, project_id)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        return _to_project(_fetch(db, project_id))
    if "default_video_provider" in changes:
        _validate_provider(changes["default_video_provider"])
    assignments: list[str] = []
    values: list = []
    for key, value in changes.items():
        if key == "archived":
            assignments.append("archived_at = ?")
            values.append(utcnow() if value else None)
        elif key == "production_rules":
            assignments.append("production_rules = ?")
            values.append(json.dumps(value))
        else:
            assignments.append(f"{key} = ?")
            values.append(value)
    assignments.append("updated_at = ?")
    values.append(utcnow())
    values.append(project_id)
    with db:
        db.execute(f"UPDATE projects SET {', '.join(assignments)} WHERE id = ?", values)
    record_activity(
        layout, bus,
        component="projects", event_type="project_updated",
        message=f"Project {project_id[:8]} updated ({', '.join(sorted(changes))}).",
        details={"fields": sorted(changes)}, project_id=project_id,
    )
    return _to_project(_fetch(db, project_id))


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: str, db=Depends(get_db), layout=Depends(get_layout), bus=Depends(get_bus)) -> None:
    row = _fetch(db, project_id)
    with db:
        db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    record_activity(
        layout, bus,
        component="projects", event_type="project_deleted",
        message=f"Project '{row['title']}' deleted.",
        details={"title": row["title"]},
    )
