import json
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

import pandas as pd
import plotly.express as px
import streamlit as st

DATA_DIR = Path(os.getenv("DATA_DIR", "."))
DATA_FILE = DATA_DIR / "tracker_data.json"
LOGO_FILE = DATA_DIR / "logo.png"
LOGOS_DIR = DATA_DIR / "logos"
APP_PASSWORD = os.getenv("APP_PASSWORD", "").strip()
DATE_FMT = "%Y-%m-%d %H:%M:%S"


@dataclass(frozen=True)
class CategoryTemplate:
    name: str
    tasks: List[str]


PROJECT_TEMPLATES: Dict[str, CategoryTemplate] = {
    "Animatic Short Film": CategoryTemplate(
        name="Animatic Short Film",
        tasks=[
            "Concept / Idea Lock",
            "Script Draft",
            "Storyboard Panels",
            "Panel Revisions",
            "Lineart",
            "Color / Value Pass",
            "Voice Recording",
            "SFX / Foley",
            "Music",
            "Edit / Assembly",
            "Subtitles",
            "Thumbnail & Metadata",
            "Upload & Publish",
        ],
    ),
    "Comic Dub": CategoryTemplate(
        name="Comic Dub",
        tasks=[
            "Comic Selection / Permission",
            "Script Adaptation",
            "Casting / Voice Assignment",
            "Voice Recording",
            "Cleanup / Noise Reduction",
            "Panel Motion / Zoom Planning",
            "Timing to Dialogue",
            "SFX",
            "Music",
            "Final Mix",
            "Thumbnail & Metadata",
            "Upload & Publish",
        ],
    ),
    "General YouTube Video": CategoryTemplate(
        name="General YouTube Video",
        tasks=[
            "Topic / Goal",
            "Research",
            "Script",
            "Assets / Visuals",
            "Recording",
            "Editing",
            "Review",
            "Thumbnail & Metadata",
            "Upload & Publish",
        ],
    ),
}

STATUS_ORDER = ["Not Started", "In Progress", "Blocked", "Review", "Done"]
STATUS_DEFAULT_PROGRESS = {
    "Not Started": 0,
    "In Progress": 50,
    "Blocked": 25,
    "Review": 85,
    "Done": 100,
}
PRIORITY_ORDER = ["Low", "Medium", "High", "Critical"]
PANEL_STATUS_ORDER = ["Not Started", "Sketch", "Lineart", "Color", "Ready"]


def now_str() -> str:
    return datetime.now().strftime(DATE_FMT)


def default_data() -> Dict[str, Any]:
    return {"projects": []}


def load_data() -> Dict[str, Any]:
    if not DATA_FILE.exists():
        return default_data()
    try:
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default_data()


def save_data(data: Dict[str, Any]) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def add_log(task: Dict[str, Any], event: str) -> None:
    task.setdefault("logs", [])
    task["logs"].insert(0, {"timestamp": now_str(), "event": event})


def create_task(name: str, assignee: str = "", due_date: str = "", priority: str = "Medium") -> Dict[str, Any]:
    return {
        "id": str(uuid4()),
        "name": name,
        "status": "Not Started",
        "progress": 0,
        "priority": priority,
        "assignee": assignee,
        "due_date": due_date,
        "notes": "",
        "logs": [{"timestamp": now_str(), "event": "Task created"}],
    }


def create_panel(panel_number: int) -> Dict[str, Any]:
    return {
        "id": str(uuid4()),
        "panel_number": panel_number,
        "title": f"Panel {panel_number}",
        "status": "Not Started",
        "assigned_to": "",
        "shot_notes": "",
        "dialogue_notes": "",
        "art_notes": "",
        "updated_at": now_str(),
        "updates": [],
    }


def create_project(name: str, project_type: str, owner: str = "", deadline: str = "") -> Dict[str, Any]:
    template = PROJECT_TEMPLATES[project_type]
    tasks = [create_task(task_name) for task_name in template.tasks]
    return {
        "id": str(uuid4()),
        "name": name,
        "project_type": project_type,
        "owner": owner,
        "deadline": deadline,
        "created_at": now_str(),
        "updated_at": now_str(),
        "notes": "",
        "tasks": tasks,
        "panel_count": 0,
        "panels": [],
        "work_reports": [],
    }


def normalize_project(project: Dict[str, Any]) -> None:
    project.setdefault("panel_count", 0)
    project.setdefault("panels", [])
    project.setdefault("work_reports", [])
    project.setdefault("tasks", [])
    project.setdefault("notes", "")
    project.setdefault("updated_at", now_str())

    for task in project["tasks"]:
        task.setdefault("logs", [])
        task.setdefault("assignee", "")
        task.setdefault("due_date", "")
        task.setdefault("priority", "Medium")
        task.setdefault("status", "Not Started")
        task.setdefault("progress", 0)
        task.setdefault("notes", "")

    ensure_panel_count(project, int(project.get("panel_count", 0)))


def normalize_data(data: Dict[str, Any]) -> Dict[str, Any]:
    data.setdefault("projects", [])
    for project in data["projects"]:
        normalize_project(project)
    return data


def ensure_panel_count(project: Dict[str, Any], target_count: int) -> None:
    target_count = max(0, target_count)
    current = project.get("panels", [])
    while len(current) < target_count:
        current.append(create_panel(len(current) + 1))
    if len(current) > target_count:
        current[:] = current[:target_count]
    for i, panel in enumerate(current, start=1):
        panel["panel_number"] = i
        panel.setdefault("id", str(uuid4()))
        panel.setdefault("title", f"Panel {i}")
        panel.setdefault("status", "Not Started")
        panel.setdefault("assigned_to", "")
        panel.setdefault("shot_notes", "")
        panel.setdefault("dialogue_notes", "")
        panel.setdefault("art_notes", "")
        panel.setdefault("updated_at", now_str())
        panel.setdefault("updates", [])
    project["panel_count"] = target_count
    project["panels"] = current


def task_progress(task: Dict[str, Any]) -> int:
    try:
        return max(0, min(100, int(task.get("progress", 0))))
    except (TypeError, ValueError):
        return 0


def project_progress(project: Dict[str, Any]) -> int:
    tasks = project.get("tasks", [])
    if not tasks:
        return 0
    avg = sum(task_progress(t) for t in tasks) / len(tasks)
    return int(round(avg))


def panel_progress(project: Dict[str, Any]) -> int:
    panels = project.get("panels", [])
    if not panels:
        return 0
    status_to_pct = {"Not Started": 0, "Sketch": 30, "Lineart": 60, "Color": 85, "Ready": 100}
    vals = [status_to_pct.get(p.get("status", "Not Started"), 0) for p in panels]
    return int(round(sum(vals) / len(vals)))


def status_breakdown(project: Dict[str, Any]) -> Dict[str, int]:
    result = {s: 0 for s in STATUS_ORDER}
    for task in project.get("tasks", []):
        status = task.get("status", "Not Started")
        result.setdefault(status, 0)
        result[status] += 1
    return result


def project_row(project: Dict[str, Any]) -> Dict[str, Any]:
    breakdown = status_breakdown(project)
    return {
        "id": project.get("id", ""),
        "Project": project.get("name", "Untitled"),
        "Type": project.get("project_type", ""),
        "Owner": project.get("owner", ""),
        "Deadline": project.get("deadline", ""),
        "Task Progress %": project_progress(project),
        "Panel Progress %": panel_progress(project),
        "Tasks": len(project.get("tasks", [])),
        "Panels": int(project.get("panel_count", 0)),
        "Done": breakdown.get("Done", 0),
        "Blocked": breakdown.get("Blocked", 0),
        "Reports": len(project.get("work_reports", [])),
        "Last Updated": project.get("updated_at", ""),
    }


def apply_updates_from_editor(project: Dict[str, Any], edited_df: pd.DataFrame) -> bool:
    changed = False
    tasks_by_id = {t["id"]: t for t in project.get("tasks", [])}
    for _, row in edited_df.iterrows():
        task = tasks_by_id.get(row["id"])
        if not task:
            continue

        new_status = str(row["status"])
        new_progress = int(row["progress"])
        new_priority = str(row["priority"])
        new_assignee = str(row["assignee"]) if row["assignee"] is not None else ""
        new_due_date = str(row["due_date"]) if row["due_date"] is not None else ""
        new_notes = str(row["notes"]) if row["notes"] is not None else ""

        if task.get("status") != new_status:
            task["status"] = new_status
            add_log(task, f"Status changed to {new_status}")
            changed = True
        if task_progress(task) != new_progress:
            task["progress"] = max(0, min(100, new_progress))
            add_log(task, f"Progress set to {new_progress}%")
            changed = True
        if task.get("priority") != new_priority:
            task["priority"] = new_priority
            add_log(task, f"Priority changed to {new_priority}")
            changed = True
        if task.get("assignee", "") != new_assignee:
            task["assignee"] = new_assignee
            add_log(task, f"Assignee changed to {new_assignee or 'Unassigned'}")
            changed = True
        if task.get("due_date", "") != new_due_date:
            task["due_date"] = new_due_date
            add_log(task, f"Due date changed to {new_due_date or 'Not set'}")
            changed = True
        if task.get("notes", "") != new_notes:
            task["notes"] = new_notes
            add_log(task, "Notes updated")
            changed = True

        if new_status in STATUS_DEFAULT_PROGRESS and task_progress(task) in (0, 25, 50, 85, 100):
            ideal = STATUS_DEFAULT_PROGRESS[new_status]
            if abs(task_progress(task) - ideal) > 40:
                task["progress"] = ideal
                add_log(task, f"Progress auto-adjusted to {ideal}% based on status")
                changed = True

    if changed:
        project["updated_at"] = now_str()
    return changed


def build_tasks_table(project: Dict[str, Any]) -> pd.DataFrame:
    rows = []
    for task in project.get("tasks", []):
        rows.append(
            {
                "id": task.get("id"),
                "task": task.get("name", ""),
                "status": task.get("status", "Not Started"),
                "progress": task_progress(task),
                "priority": task.get("priority", "Medium"),
                "assignee": task.get("assignee", ""),
                "due_date": task.get("due_date", ""),
                "notes": task.get("notes", ""),
            }
        )
    return pd.DataFrame(rows)


def build_panel_table(project: Dict[str, Any]) -> pd.DataFrame:
    rows = []
    for panel in project.get("panels", []):
        rows.append(
            {
                "id": panel.get("id"),
                "panel_number": panel.get("panel_number"),
                "title": panel.get("title", ""),
                "status": panel.get("status", "Not Started"),
                "assigned_to": panel.get("assigned_to", ""),
            }
        )
    return pd.DataFrame(rows)


def list_logo_files() -> List[Path]:
    logos: List[Path] = []
    if LOGO_FILE.exists():
        logos.append(LOGO_FILE)
    if LOGOS_DIR.exists():
        for p in sorted(LOGOS_DIR.iterdir()):
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
                logos.append(p)
    return logos


def save_uploaded_logos(uploaded_logos: List[Any]) -> Tuple[int, int]:
    if not uploaded_logos:
        return (0, 0)

    saved = 0
    failed = 0
    LOGOS_DIR.mkdir(parents=True, exist_ok=True)
    for uploaded_logo in uploaded_logos:
        try:
            ext = Path(uploaded_logo.name).suffix.lower() or ".png"
            safe_name = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid4().hex[:6]}{ext}"
            (LOGOS_DIR / safe_name).write_bytes(uploaded_logo.getbuffer())
            saved += 1
        except OSError:
            failed += 1
    return (saved, failed)


def render_header(logo_files: List[Path]) -> None:
    c1, c2 = st.columns([1, 6], vertical_alignment="center")
    with c1:
        if logo_files:
            st.image(str(logo_files[0]), width=92)
    with c2:
        st.title("Twinleaf Production Tracker")
        st.caption("Track project progress, panel-level details, and contributor check-ins.")
        st.markdown('<div class="brand-pill">Animatics • Comic Dubs • YouTube Production</div>', unsafe_allow_html=True)
        if len(logo_files) > 1:
            badge_cols = st.columns(min(4, len(logo_files) - 1))
            for idx, badge_col in enumerate(badge_cols):
                with badge_col:
                    st.image(str(logo_files[idx + 1]), width=66)


def render_dashboard(data: Dict[str, Any]) -> None:
    projects = data.get("projects", [])
    if not projects:
        st.info("No projects yet. Add your first project from the sidebar.")
        return

    rows = [project_row(p) for p in projects]
    df = pd.DataFrame(rows).sort_values(["Task Progress %", "Last Updated"], ascending=[False, False])

    total_projects = len(projects)
    avg_progress = int(round(df["Task Progress %"].mean())) if not df.empty else 0
    blocked_count = int(df["Blocked"].sum()) if not df.empty else 0
    reports_count = int(df["Reports"].sum()) if not df.empty else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Projects", total_projects)
    c2.metric("Avg Task Progress", f"{avg_progress}%")
    c3.metric("Blocked Tasks", blocked_count)
    c4.metric("Contributor Reports", reports_count)

    st.subheader("Task Progress by Project")
    fig = px.bar(
        df.sort_values("Task Progress %", ascending=True),
        x="Task Progress %",
        y="Project",
        color="Type",
        orientation="h",
        text="Task Progress %",
    )
    fig.update_layout(height=340, margin=dict(l=20, r=20, t=20, b=20))
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Project Table")
    st.dataframe(
        df.drop(columns=["id"]),
        hide_index=True,
        use_container_width=True,
        column_config={
            "Task Progress %": st.column_config.ProgressColumn("Task Progress %", min_value=0, max_value=100),
            "Panel Progress %": st.column_config.ProgressColumn("Panel Progress %", min_value=0, max_value=100),
        },
    )


def render_task_editor(project: Dict[str, Any], data: Dict[str, Any]) -> bool:
    st.markdown("### Edit Tasks")
    task_df = build_tasks_table(project)
    edited = st.data_editor(
        task_df,
        use_container_width=True,
        hide_index=True,
        disabled=["id", "task"],
        column_config={
            "id": st.column_config.TextColumn("id"),
            "task": st.column_config.TextColumn("Task", width="medium"),
            "status": st.column_config.SelectboxColumn("Status", options=STATUS_ORDER),
            "progress": st.column_config.NumberColumn("Progress", min_value=0, max_value=100, step=5),
            "priority": st.column_config.SelectboxColumn("Priority", options=PRIORITY_ORDER),
            "assignee": st.column_config.TextColumn("Assignee"),
            "due_date": st.column_config.TextColumn("Due Date", help="YYYY-MM-DD"),
            "notes": st.column_config.TextColumn("Notes", width="large"),
        },
        key=f"task_editor_{project['id']}",
    )

    changed = False
    if st.button("Save Task Updates", type="primary"):
        changed = apply_updates_from_editor(project, edited)
        if changed:
            save_data(data)
            st.success("Task updates saved.")
        else:
            st.info("No changes detected.")
    return changed


def render_panel_editor(project: Dict[str, Any], data: Dict[str, Any]) -> bool:
    st.markdown("### Panels")
    panel_count = int(project.get("panel_count", 0))
    new_count = st.number_input(
        "Number of Panels",
        min_value=0,
        step=1,
        value=panel_count,
        key=f"panel_count_{project['id']}",
    )

    changed = False
    if st.button("Apply Panel Count"):
        ensure_panel_count(project, int(new_count))
        project["updated_at"] = now_str()
        save_data(data)
        st.success("Panel count updated.")
        changed = True

    if int(project.get("panel_count", 0)) == 0:
        st.info("Set panel count to start panel-level tracking.")
        return changed

    panel_df = build_panel_table(project)
    edited_panels = st.data_editor(
        panel_df,
        use_container_width=True,
        hide_index=True,
        disabled=["id", "panel_number"],
        column_config={
            "id": st.column_config.TextColumn("id"),
            "panel_number": st.column_config.NumberColumn("Panel #"),
            "title": st.column_config.TextColumn("Title"),
            "status": st.column_config.SelectboxColumn("Status", options=PANEL_STATUS_ORDER),
            "assigned_to": st.column_config.TextColumn("Assigned To"),
        },
        key=f"panel_editor_{project['id']}",
    )

    if st.button("Save Panel Table"):
        panel_by_id = {p["id"]: p for p in project["panels"]}
        panel_changes = False
        for _, row in edited_panels.iterrows():
            panel = panel_by_id.get(row["id"])
            if not panel:
                continue
            title = str(row["title"])
            status = str(row["status"])
            assigned_to = str(row["assigned_to"]) if row["assigned_to"] is not None else ""
            if panel.get("title") != title:
                panel["title"] = title
                panel_changes = True
            if panel.get("status") != status:
                panel["status"] = status
                panel.setdefault("updates", []).insert(0, {"timestamp": now_str(), "event": f"Status changed to {status}"})
                panel_changes = True
            if panel.get("assigned_to") != assigned_to:
                panel["assigned_to"] = assigned_to
                panel_changes = True
            panel["updated_at"] = now_str()
        if panel_changes:
            project["updated_at"] = now_str()
            save_data(data)
            st.success("Panel table saved.")
            changed = True
        else:
            st.info("No panel table changes detected.")

    st.markdown("#### Individual Panel Details")
    panel_choice = st.selectbox(
        "Select Panel",
        options=project.get("panels", []),
        format_func=lambda p: f"Panel {p.get('panel_number')}: {p.get('title', '')}",
        key=f"panel_detail_select_{project['id']}",
    )
    if panel_choice:
        with st.form(key=f"panel_detail_form_{project['id']}_{panel_choice['id']}"):
            shot_notes = st.text_area("Shot / Camera Notes", value=panel_choice.get("shot_notes", ""), height=80)
            dialogue_notes = st.text_area("Dialogue / Audio Notes", value=panel_choice.get("dialogue_notes", ""), height=80)
            art_notes = st.text_area("Art Direction Notes", value=panel_choice.get("art_notes", ""), height=100)
            save_panel_details = st.form_submit_button("Save Panel Details")
            if save_panel_details:
                panel_choice["shot_notes"] = shot_notes
                panel_choice["dialogue_notes"] = dialogue_notes
                panel_choice["art_notes"] = art_notes
                panel_choice["updated_at"] = now_str()
                panel_choice.setdefault("updates", []).insert(0, {"timestamp": now_str(), "event": "Panel details updated"})
                project["updated_at"] = now_str()
                save_data(data)
                st.success("Panel details saved.")
                changed = True

    return changed


def render_work_reports(project: Dict[str, Any]) -> None:
    st.markdown("### Contributor Work Reports")
    reports = project.get("work_reports", [])
    if not reports:
        st.caption("No contributor reports yet.")
        return
    for report in reports[:20]:
        label = (
            f"**{report.get('contributor', 'Unknown')}** "
            f"- {report.get('hours', 0)}h on {report.get('timestamp', '')}"
        )
        st.write(label)
        st.write(
            f"- Scope: `{report.get('scope', 'General')}` | "
            f"Task: `{report.get('task_name', 'General update')}` | "
            f"Panel: `{report.get('panel_ref', 'N/A')}`"
        )
        if report.get("note"):
            st.write(f"- Note: {report['note']}")
        if report.get("blocker"):
            st.write(f"- Blocker: {report['blocker']}")


def render_project_view(data: Dict[str, Any], selected_project_id: str) -> bool:
    project = next((p for p in data.get("projects", []) if p.get("id") == selected_project_id), None)
    if not project:
        st.warning("Select a project.")
        return False

    progress = project_progress(project)
    p_progress = panel_progress(project)
    st.subheader(f"{project['name']} ({project['project_type']})")
    c1, c2 = st.columns(2)
    c1.progress(progress / 100, text=f"Task Progress: {progress}%")
    c2.progress(p_progress / 100, text=f"Panel Progress: {p_progress}%")

    summary_c1, summary_c2, summary_c3, summary_c4 = st.columns(4)
    breakdown = status_breakdown(project)
    summary_c1.metric("Tasks", len(project.get("tasks", [])))
    summary_c2.metric("Panels", int(project.get("panel_count", 0)))
    summary_c3.metric("Done", breakdown.get("Done", 0))
    summary_c4.metric("Blocked", breakdown.get("Blocked", 0))

    changed = render_task_editor(project, data)
    changed = render_panel_editor(project, data) or changed

    with st.expander("Add Custom Task"):
        with st.form(key=f"custom_task_form_{selected_project_id}", clear_on_submit=True):
            task_name = st.text_input("Task Name")
            assignee = st.text_input("Assignee")
            due_date = st.text_input("Due Date (YYYY-MM-DD)")
            priority = st.selectbox("Priority", PRIORITY_ORDER, index=1)
            add_task_submit = st.form_submit_button("Add Task")
            if add_task_submit and task_name.strip():
                project["tasks"].append(
                    create_task(task_name.strip(), assignee=assignee.strip(), due_date=due_date.strip(), priority=priority)
                )
                project["updated_at"] = now_str()
                save_data(data)
                st.success("Task added.")
                changed = True

    with st.expander("Task Activity Log"):
        chosen_task = st.selectbox(
            "Choose Task",
            options=project.get("tasks", []),
            format_func=lambda t: t.get("name", "Untitled"),
            key=f"log_task_select_{selected_project_id}",
        )
        if chosen_task:
            logs = chosen_task.get("logs", [])
            if logs:
                for item in logs[:25]:
                    st.write(f"- `{item.get('timestamp', '')}` {item.get('event', '')}")
            else:
                st.write("No logs yet.")

    render_work_reports(project)
    return changed


def render_contributor_portal(data: Dict[str, Any]) -> bool:
    st.subheader("Contributor Check-in")
    projects = data.get("projects", [])
    if not projects:
        st.info("No projects available yet.")
        return False

    with st.form("contributor_checkin_form", clear_on_submit=True):
        contributor = st.text_input("Your Name")
        project = st.selectbox("Project", options=projects, format_func=lambda p: p.get("name", "Untitled"))

        scope = st.selectbox("Update Scope", ["General", "Task", "Panel"])
        task_options = ["General update"] + [t.get("name", "Untitled task") for t in project.get("tasks", [])]
        task_name = st.selectbox("Task (optional)", options=task_options)

        panel_options = ["N/A"] + [f"Panel {p['panel_number']}: {p.get('title', '')}" for p in project.get("panels", [])]
        panel_ref = st.selectbox("Panel (optional)", options=panel_options)

        hours = st.number_input("Hours Worked", min_value=0.0, step=0.5, value=0.0)
        personal_progress = st.slider("Your Progress On This Work (%)", min_value=0, max_value=100, value=50, step=5)
        note = st.text_area("What did you complete?")
        blocker = st.text_input("Any blocker?")
        submit = st.form_submit_button("Submit Work Report")

        if submit:
            if not contributor.strip():
                st.error("Name is required.")
                return False

            report = {
                "id": str(uuid4()),
                "timestamp": now_str(),
                "contributor": contributor.strip(),
                "scope": scope,
                "task_name": task_name,
                "panel_ref": panel_ref,
                "hours": float(hours),
                "personal_progress": int(personal_progress),
                "note": note.strip(),
                "blocker": blocker.strip(),
            }
            project.setdefault("work_reports", []).insert(0, report)
            project["updated_at"] = now_str()

            if task_name != "General update":
                task = next((t for t in project.get("tasks", []) if t.get("name") == task_name), None)
                if task:
                    add_log(
                        task,
                        f"{contributor.strip()} reported {hours:.1f}h ({personal_progress}%) - {note.strip() or 'No note'}",
                    )

            if panel_ref != "N/A":
                panel = next(
                    (p for p in project.get("panels", []) if panel_ref.startswith(f"Panel {p.get('panel_number')}:")),
                    None,
                )
                if panel:
                    panel.setdefault("updates", []).insert(
                        0,
                        {
                            "timestamp": now_str(),
                            "event": f"{contributor.strip()} reported {hours:.1f}h - {note.strip() or 'No note'}",
                        },
                    )
                    panel["updated_at"] = now_str()

            save_data(data)
            st.success("Work report submitted.")
            return True

    st.markdown("### Recent Reports")
    all_reports: List[Dict[str, Any]] = []
    for p in projects:
        for r in p.get("work_reports", []):
            all_reports.append({"project": p.get("name", "Untitled"), **r})
    if not all_reports:
        st.caption("No submissions yet.")
        return False
    report_df = pd.DataFrame(all_reports).sort_values("timestamp", ascending=False)
    st.dataframe(
        report_df[["timestamp", "project", "contributor", "scope", "task_name", "panel_ref", "hours", "personal_progress"]],
        hide_index=True,
        use_container_width=True,
    )
    return False


def render_sidebar(data: Dict[str, Any]) -> Dict[str, Optional[str]]:
    st.sidebar.header("Project Controls")
    mode = st.sidebar.radio("Mode", ["Dashboard", "Project Manager", "Contributor Check-in"], index=0)

    with st.sidebar.form("new_project_form", clear_on_submit=True):
        st.markdown("### Add Project")
        project_name = st.text_input("Project Name")
        project_type = st.selectbox("Project Type", list(PROJECT_TEMPLATES.keys()))
        owner = st.text_input("Owner / Lead")
        deadline = st.text_input("Deadline (YYYY-MM-DD)")
        submitted = st.form_submit_button("Create Project")
        if submitted:
            if not project_name.strip():
                st.sidebar.error("Project name is required.")
            else:
                data["projects"].append(
                    create_project(
                        name=project_name.strip(),
                        project_type=project_type,
                        owner=owner.strip(),
                        deadline=deadline.strip(),
                    )
                )
                save_data(data)
                st.sidebar.success("Project created.")

    st.sidebar.markdown("---")
    uploaded_logos = st.sidebar.file_uploader(
        "Upload Logos",
        type=["png", "jpg", "jpeg", "webp"],
        accept_multiple_files=True,
        help="Upload one or more logo variants. They will appear in the header badges.",
    )
    if st.sidebar.button("Save Logos") and uploaded_logos:
        saved_count, failed_count = save_uploaded_logos(uploaded_logos)
        if saved_count:
            st.sidebar.success(f"Saved {saved_count} logo(s).")
        if failed_count:
            st.sidebar.error(f"Failed to save {failed_count} logo(s).")

    current_logos = list_logo_files()
    if current_logos:
        st.sidebar.caption("Current brand assets")
        st.sidebar.image([str(p) for p in current_logos[:4]], width=72)

    selected_project_id: Optional[str] = None
    if mode == "Project Manager":
        options = {f"{p['name']} [{project_progress(p)}%]": p["id"] for p in data.get("projects", [])}
        if options:
            selected = st.sidebar.selectbox("Open Project", list(options.keys()))
            selected_project_id = options[selected]
        else:
            st.sidebar.caption("No projects yet.")

    return {"mode": mode, "selected_project_id": selected_project_id}


def inject_styles() -> None:
    st.markdown(
        """
        <style>
          :root {
            --tl-brown-dark: #6f3310;
            --tl-brown-mid: #8a4a23;
            --tl-copper: #b55f34;
            --tl-leaf: #d4b162;
            --tl-leaf-light: #ebd08a;
            --tl-cream: #f8f2e4;
          }
          .main .block-container {
            padding-top: 1rem;
            padding-bottom: 2rem;
            max-width: 1300px;
            background:
              radial-gradient(900px 300px at 5% -20%, #f4e4bf88 0%, #ffffff00 70%),
              radial-gradient(700px 250px at 90% -15%, #d5af5b66 0%, #ffffff00 70%),
              linear-gradient(180deg, #fffdf6 0%, #fff4dc 100%);
          }
          h1, h2, h3 {
            letter-spacing: .3px;
            color: var(--tl-brown-dark);
            text-shadow: 0 1px 0 #fff2d8;
          }
          [data-testid="stMetricValue"] {
            font-size: 1.35rem;
            color: var(--tl-brown-mid);
          }
          .stProgress > div > div > div > div {
            background: linear-gradient(90deg, var(--tl-copper), var(--tl-leaf));
          }
          [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #fffaf0, #f5ebd4);
            border-right: 1px solid #e6d5aa;
          }
          .stButton > button {
            border-radius: 10px;
            border: 1px solid #d5b77d;
            background: linear-gradient(180deg, #fff6e6, #f4e0b4);
            color: var(--tl-brown-dark);
            font-weight: 600;
            box-shadow: 0 2px 6px #b97a2a2b;
          }
          .stButton > button:hover {
            border-color: #c7994a;
            color: #5c2a0d;
            transform: translateY(-1px);
          }
          .brand-pill {
            display: inline-block;
            margin-top: .15rem;
            padding: .35rem .65rem;
            border: 1px solid #dfbf83;
            border-radius: 999px;
            background: linear-gradient(180deg, #fff4dc, #f4dfb2);
            color: var(--tl-brown-mid);
            font-size: .82rem;
            font-weight: 600;
            letter-spacing: .2px;
            box-shadow: 0 3px 10px #b57c1f2b;
          }
          [data-testid="stMetric"] {
            background: linear-gradient(180deg, #fff8ea, #f4e5c4);
            border: 1px solid #e3c689;
            border-radius: 12px;
            padding: 12px;
            box-shadow: 0 2px 8px #8a4a231a;
          }
          [data-testid="stDataFrame"] {
            border: 1px solid #e7c98a;
            border-radius: 10px;
            box-shadow: 0 1px 6px #9b5b2f14;
          }
          div[data-baseweb="select"] > div {
            border-color: #d2ad62;
          }
          .stTextInput > div > div > input,
          .stTextArea textarea {
            border-color: #d5b77d;
          }
        </style>
        """,
        unsafe_allow_html=True,
    )


def require_access() -> bool:
    if not APP_PASSWORD:
        return True
    if st.session_state.get("authed"):
        return True

    st.title("Twinleaf Tracker")
    st.info("This workspace is password-protected.")
    with st.form("login_form"):
        password = st.text_input("Access Password", type="password")
        submit = st.form_submit_button("Enter")
        if submit:
            if password == APP_PASSWORD:
                st.session_state["authed"] = True
                st.rerun()
            else:
                st.error("Incorrect password.")
    return False


def main() -> None:
    st.set_page_config(page_title="Twinleaf Production Tracker", page_icon="🍂", layout="wide")
    inject_styles()
    if not require_access():
        return
    render_header(list_logo_files())

    data = normalize_data(load_data())
    nav = render_sidebar(data)
    mode = nav["mode"]
    selected_project_id = nav["selected_project_id"]

    if mode == "Dashboard":
        render_dashboard(data)
    elif mode == "Contributor Check-in":
        changed = render_contributor_portal(data)
        if changed:
            st.rerun()
    else:
        if selected_project_id is None:
            st.info("Select a project from the sidebar.")
            return
        changed = render_project_view(data, selected_project_id)
        if changed:
            st.rerun()


if __name__ == "__main__":
    main()
