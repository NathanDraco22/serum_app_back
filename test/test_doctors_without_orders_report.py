import pytest

from serum.core.reports.generators import generate_doctors_without_orders_report


class _FakeCursor:
    def __init__(self, docs: list[dict]):
        self._docs = docs

    async def to_list(self, length=None):
        return list(self._docs)

    async def close(self):
        return None


class _FakeCollection:
    def __init__(self, docs: list[dict]):
        self._docs = docs

    def find(self, query: dict, projection: dict | None = None):
        filtered = []
        for d in self._docs:
            if query.get("isDeleted") == {"$ne": True} and d.get("isDeleted") is True:
                continue
            if "originBranch" in query and d.get("originBranch") != query["originBranch"]:
                continue
            filtered.append(d)
        return _FakeCursor(filtered)

    async def aggregate(self, pipeline: list[dict]):
        match = pipeline[0]["$match"]
        start = match["createdAt"]["$gte"]
        end = match["createdAt"]["$lte"]
        seen: set[str] = set()
        for o in self._docs:
            if o.get("isDeleted") is True:
                continue
            if o.get("status") == "cancelled":
                continue
            created = o.get("createdAt", 0)
            if not (start <= created <= end):
                continue
            doc_id = o.get("doctorId")
            if doc_id:
                seen.add(doc_id)
        return _FakeCursor([{"_id": doc_id} for doc_id in seen])


class _FakeCollectionHolder:
    def __init__(self, col):
        self._collection = col


@pytest.mark.asyncio
async def test_doctors_without_orders_excludes_active_and_filters_by_origin_branch(
    monkeypatch,
):
    doctors = [
        {
            "id": "D1",
            "name": "Dra. Ana López",
            "specialty": "Pediatría",
            "phone": "8888-1111",
            "email": "ana@example.com",
            "cardId": "001-123",
            "originBranch": "B1",
            "isDeleted": False,
        },
        {
            "id": "D2",
            "name": "Dr. Carlos Ruiz",
            "specialty": "Medicina Interna",
            "phone": "8888-2222",
            "email": None,
            "cardId": None,
            "originBranch": "B1",
            "isDeleted": False,
        },
        {
            "id": "D3",
            "name": "Dra. Elena Gómez",
            "specialty": "Ginecología",
            "phone": None,
            "email": "elena@example.com",
            "cardId": None,
            "originBranch": "B2",
            "isDeleted": False,
        },
        {
            "id": "D4",
            "name": "Dr. Borrado",
            "specialty": "General",
            "originBranch": "B1",
            "isDeleted": True,
        },
    ]

    orders = [
        # D1 tiene orden válida en el rango
        {
            "id": "O1",
            "doctorId": "D1",
            "branchId": "B1",
            "createdAt": 1500,
            "status": "completed",
            "isDeleted": False,
        },
        # D2 solo tiene una orden cancelada -> debe aparecer sin órdenes
        {
            "id": "O2",
            "doctorId": "D2",
            "branchId": "B1",
            "createdAt": 1600,
            "status": "cancelled",
            "isDeleted": False,
        },
    ]

    async def fake_branches_map():
        return {"B1": "Sede Central", "B2": "Sede Norte"}

    import importlib

    gen_mod = importlib.import_module(
        "serum.core.reports.generators.generate_doctors_without_orders_report"
    )

    monkeypatch.setattr(gen_mod, "get_branches_map", fake_branches_map)
    monkeypatch.setattr(
        gen_mod.DoctorsCollection,
        "get_instance",
        classmethod(lambda cls: _FakeCollectionHolder(_FakeCollection(doctors))),
    )
    monkeypatch.setattr(
        gen_mod.OrdersCollection,
        "get_instance",
        classmethod(lambda cls: _FakeCollectionHolder(_FakeCollection(orders))),
    )

    # 1. Global: D2 (B1) y D3 (B2)
    res_all = await generate_doctors_without_orders_report(
        start_date=1000, end_date=2000, branch_id=None
    )
    assert res_all.summary.totalInactiveDoctors == 2
    assert [d.doctorId for d in res_all.summary.doctors] == ["D2", "D3"]
    assert res_all.summary.doctors[0].originBranchName == "Sede Central"

    # 2. Filtrado por originBranch B1: solo D2
    res_b1 = await generate_doctors_without_orders_report(
        start_date=1000, end_date=2000, branch_id="B1"
    )
    assert res_b1.summary.totalInactiveDoctors == 1
    assert [d.doctorId for d in res_b1.summary.doctors] == ["D2"]
    assert len(res_b1.byBranch) == 1
    assert res_b1.byBranch[0].branchId == "B1"
