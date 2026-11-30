def get_employer_statistics(db: Session, recruiter_id: int) -> dict:
    """KPI cho trang quản lý Nhà tuyển dụng (recruiter_id = employer_profiles.id)."""
    profile = db.query(EmployerProfile).filter(EmployerProfile.id == recruiter_id).first()
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Không tìm thấy hồ sơ nhà tuyển dụng (id = {recruiter_id})",
        )
    job_ids = [
        row[0]
        for row in db.query(Job.id)
        .filter((Job.recruiter_id == recruiter_id) | (Job.employer_id == profile.user_id))
        .all()
    ]
    jobs_by_status = {s.value: 0 for s in JobStatusEnum}
    if job_ids:
        for st, cnt in (
            db.query(Job.status, func.count(Job.id))
            .filter(Job.id.in_(job_ids))
            .group_by(Job.status)
            .all()
        ):
            jobs_by_status[st.value if hasattr(st, "value") else str(st)] = int(cnt)

    apps_by_status = {s.value: 0 for s in ApplicationStatusNameEnum}
    if job_ids:
        rows = (
            db.query(ApplicationStatusRef.name, func.count(Application.id))
            .join(Application, Application.status_id == ApplicationStatusRef.id)
            .filter(Application.job_id.in_(job_ids))
            .group_by(ApplicationStatusRef.name)
            .all()
        )
        for name, cnt in rows:
            apps_by_status[name] = int(cnt)
    total_apps = sum(apps_by_status.values())
    accepted = apps_by_status.get("accepted", 0)
    return {
        "recruiter_id": recruiter_id,
        "jobs": {"total": len(job_ids), **jobs_by_status},
        "applications": {
            "total": total_apps,
            "by_status": apps_by_status,
            "new": apps_by_status.get("submitted", 0),
            "accepted": accepted,
            "success_rate_percent": round(accepted / total_apps * 100, 2) if total_apps else 0.0,
        },
