from serum.core.reports.generators.reports_helpers import get_branches_map
from serum.core.reports.reports_pipelines import ReportsPipelines
from serum.core.reports.reports_schemas import (
    DoctorsWithoutOrdersBranchReport,
    DoctorsWithoutOrdersReportResponse,
    DoctorsWithoutOrdersSummary,
    InactiveDoctorItem,
)
from serum.services.mongo_collections.v1 import DoctorsCollection, OrdersCollection


async def generate_doctors_without_orders_report(
    start_date: int,
    end_date: int,
    branch_id: str | None = None,
) -> DoctorsWithoutOrdersReportResponse:
    """Genera el listado de médicos vigentes sin órdenes válidas en el período."""
    doctors_col = DoctorsCollection.get_instance()._collection
    orders_col = OrdersCollection.get_instance()._collection
    branches_map = await get_branches_map()

    doctors_docs = await ReportsPipelines.fetch_active_doctors(
        doctors_col, branch_id=branch_id
    )
    active_doctor_ids = await ReportsPipelines.get_active_doctor_ids_in_period(
        orders_col, start_date=start_date, end_date=end_date
    )

    inactive_doctors: list[InactiveDoctorItem] = []
    by_branch_map: dict[str, list[InactiveDoctorItem]] = {}

    for doc in doctors_docs:
        doc_id = str(doc.get("id") or "")
        if not doc_id or doc_id in active_doctor_ids:
            continue

        origin_branch = str(doc.get("originBranch") or "unknown")
        origin_branch_name = branches_map.get(
            origin_branch, f"Sucursal {origin_branch}"
        )

        item = InactiveDoctorItem(
            doctorId=doc_id,
            doctorName=str(doc.get("name") or "Médico sin nombre"),
            specialty=str(doc.get("specialty") or ""),
            phone=doc.get("phone"),
            email=doc.get("email"),
            cardId=doc.get("cardId"),
            originBranch=origin_branch,
            originBranchName=origin_branch_name,
        )
        inactive_doctors.append(item)
        by_branch_map.setdefault(origin_branch, []).append(item)

    inactive_doctors.sort(key=lambda d: d.doctorName.lower())

    by_branch_list: list[DoctorsWithoutOrdersBranchReport] = []
    if branch_id and branch_id not in by_branch_map:
        by_branch_list.append(
            DoctorsWithoutOrdersBranchReport(
                branchId=branch_id,
                branchName=branches_map.get(branch_id, f"Sucursal {branch_id}"),
                doctors=[],
            )
        )

    for b_id, d_list in by_branch_map.items():
        d_list.sort(key=lambda d: d.doctorName.lower())
        by_branch_list.append(
            DoctorsWithoutOrdersBranchReport(
                branchId=b_id,
                branchName=branches_map.get(b_id, f"Sucursal {b_id}"),
                doctors=d_list,
            )
        )

    summary = DoctorsWithoutOrdersSummary(
        totalInactiveDoctors=len(inactive_doctors),
        doctors=inactive_doctors,
    )

    return DoctorsWithoutOrdersReportResponse(
        startDate=start_date,
        endDate=end_date,
        summary=summary,
        byBranch=by_branch_list,
    )
