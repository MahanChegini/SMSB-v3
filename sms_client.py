import httpx

from config import SMS_API_BASE

STATUS_MESSAGES = {
    0: "مشکلی در سامانه رخ داده است",
    10: "کلید وب‌سرویس نامعتبر است",
    11: "کلید وب‌سرویس غیرفعال است",
    12: "کلید وب‌سرویس محدود به IP‌های تعریف شده می‌باشد",
    13: "حساب کاربری غیرفعال است",
    14: "حساب کاربری در حالت تعلیق قرار دارد",
    20: "تعداد درخواست بیشتر از حد مجاز است",
    101: "شماره خط نامعتبر می‌باشد",
    102: "اعتبار کافی نمی‌باشد",
    111: "با این شناسه ارسالی ثبت نشده است",
    112: "رکوردی برای حذف یافت نشد",
}


class SmsIrError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        self.message = message
        super().__init__(message)


class SmsIrClient:
    def __init__(self, api_key: str):
        self.api_key = api_key

    async def _request(self, method: str, path: str, params: dict | None = None) -> dict | list | float | int:
        headers = {"X-API-KEY": self.api_key, "Accept": "application/json"}
        url = f"{SMS_API_BASE}{path}"
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(method, url, headers=headers, params=params)

        try:
            body = response.json()
        except Exception:
            raise SmsIrError(-1, f"پاسخ نامعتبر از سرور (کد {response.status_code})")

        status = body.get("status")
        message = body.get("message", "خطای نامشخص")

        if status != 1:
            hint = STATUS_MESSAGES.get(status, message)
            raise SmsIrError(status, hint)

        return body.get("data")

    async def get_credit(self) -> float:
        return await self._request("GET", "/credit")

    async def get_lines(self) -> list:
        return await self._request("GET", "/line")

    async def get_send_report(self, message_id: int) -> dict:
        return await self._request("GET", f"/send/{message_id}")

    async def get_send_packs(self, page_size: int = 10, page_number: int = 1) -> list:
        return await self._request(
            "GET",
            "/send/pack",
            {"pageSize": page_size, "pageNumber": page_number},
        )

    async def get_send_pack(self, pack_id: str) -> list:
        return await self._request("GET", f"/send/pack/{pack_id}")

    async def get_send_live(self, page_size: int = 10, page_number: int = 1) -> list:
        return await self._request(
            "GET",
            "/send/live",
            {"pageSize": page_size, "pageNumber": page_number},
        )

    async def get_send_archive(
        self,
        page_size: int = 10,
        page_number: int = 1,
        from_date: int | None = None,
        to_date: int | None = None,
    ) -> list:
        params: dict = {"pageSize": page_size, "pageNumber": page_number}
        if from_date:
            params["fromDate"] = from_date
        if to_date:
            params["toDate"] = to_date
        return await self._request("GET", "/send/archive", params)

    async def get_receive_latest(self, count: int = 10) -> list:
        return await self._request("GET", "/receive/latest", {"count": count})

    async def get_receive_live(
        self,
        page_size: int = 10,
        page_number: int = 1,
        sort_by_newest: bool = True,
    ) -> list:
        return await self._request(
            "GET",
            "/receive/live",
            {
                "pageSize": page_size,
                "pageNumber": page_number,
                "sortByNewest": sort_by_newest,
            },
        )

    async def get_receive_archive(
        self,
        page_size: int = 10,
        page_number: int = 1,
        from_date: int | None = None,
        to_date: int | None = None,
    ) -> list:
        params: dict = {"pageSize": page_size, "pageNumber": page_number}
        if from_date:
            params["fromDate"] = from_date
        if to_date:
            params["toDate"] = to_date
        return await self._request("GET", "/receive/archive", params)
