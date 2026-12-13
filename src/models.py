"""Data models for the apartment management system."""

import json
from typing import Dict, List

from pydantic import BaseModel


class Parameters(BaseModel):
    """Configuration parameters for the apartment management system."""

    apartments_json_path: str = "data/apartments.json"
    """Path to the JSON file containing apartment definitions."""

    tenants_json_path: str = "data/tenants.json"
    """Path to the JSON file containing tenant records."""

    transfers_json_path: str = "data/transfers.json"
    """Path to the JSON file containing financial transfers."""

    bills_json_path: str = "data/bills.json"
    """Path to the JSON file containing apartment bills."""

    tenants_blacklist_json_path: str = "data/tenants_blacklist.json"
    """Path to the JSON file containing blacklisted tenants."""

    apartment_events_json_path: str = "data/apartment_events.json"
    """Path to the JSON file containing apartment maintenance events."""

    max_transfer_pln: float = 4500.0
    """Maximum allowed incoming transfer amount in PLN."""

    max_refund_pln: float = 2500.0
    """Maximum allowed outgoing refund amount (absolute value) in PLN."""


class Room(BaseModel):
    """A room model inside an apartment."""

    name: str
    """Display name of the room."""

    area_m2: float
    """Floor area of the room in square meters."""


class Apartment(BaseModel):
    """An apartment model containing details about the apartment and its rooms."""

    key: str
    """Unique identifier key of the apartment."""

    name: str
    """Human-readable name of the apartment."""

    location: str
    """Street address or location description."""

    area_m2: float
    """Total floor area of the apartment in square meters."""

    rooms: Dict[str, Room]
    """Mapping of room keys to `Room` instances."""

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Apartment"]:
        """Load apartments from a JSON file.

        Args:
        ----
            file_path (str): Path to the apartments JSON file.

        Returns:
        -------
            Dict[str, Apartment]: Dictionary mapping apartment keys to `Apartment` objects.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of apartments"
        return {key: Apartment(**apartment) for key, apartment in data.items()}


class Tenant(BaseModel):
    """A tenant model in the apartment management system."""

    name: str
    """Full name of the tenant."""

    apartment: str
    """Key of the apartment rented by the tenant."""

    room: str
    """Key of the room assigned to the tenant."""

    rent_pln: float
    """Monthly rent amount in PLN."""

    deposit_pln: float
    """Required security deposit amount in PLN."""

    date_agreement_from: str
    """Start date of the rental agreement (`YYYY-MM-DD`)."""

    date_agreement_to: str
    """End date of the rental agreement (`YYYY-MM-DD`)."""

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Tenant"]:
        """Load tenants from a JSON file.

        Args:
        ----
            file_path (str): Path to the tenants JSON file.

        Returns:
        -------
            Dict[str, Tenant]: Dictionary mapping tenant keys to `Tenant` objects.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of tenants"
        return {key: Tenant(**tenant) for key, tenant in data.items()}


class TenantBlacklistEntry(BaseModel):
    """A blacklist entry for a tenant in the apartment management system."""

    tenant: str
    """Full name of the blacklisted tenant."""

    reason: str
    """Reason why the tenant was added to the blacklist."""

    @staticmethod
    def from_json_file(file_path: str) -> List["TenantBlacklistEntry"]:
        """Load tenant blacklist entries from a JSON file.

        Args:
        ----
            file_path (str): Path to the tenant blacklist JSON file.

        Returns:
        -------
            List[TenantBlacklistEntry]: List of `TenantBlacklistEntry` objects.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of blacklist entries"
        return [TenantBlacklistEntry(**entry) for entry in data]


class Transfer(BaseModel):
    """A transfer model representing a financial transaction in the apartment management system."""

    amount_pln: float
    """Transfer amount in PLN (negative values represent refunds)."""

    date: str
    """Date when the transfer was executed (`YYYY-MM-DD`)."""

    settlement_year: int | None
    """Settlement year to which the transfer applies, or `None` for non-monthly transfers."""

    settlement_month: int | None
    """Settlement month (1-12) to which the transfer applies, or `None`."""

    tenant: str
    """Key of the tenant who made or received the transfer."""

    type: str | None = None
    """Optional transfer category (e.g., `'rent'`, `'deposit'`)."""

    @staticmethod
    def from_json_file(file_path: str) -> List["Transfer"]:
        """Load transfers from a JSON file.

        Args:
        ----
            file_path (str): Path to the transfers JSON file.

        Returns:
        -------
            List[Transfer]: List of `Transfer` objects.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of transfers"
        return [Transfer(**transfer) for transfer in data]


class Bill(BaseModel):
    """A bill model representing a financial obligation in the apartment management system."""

    amount_pln: float
    """Bill amount in PLN."""

    date_due: str
    """Payment due date (`YYYY-MM-DD`)."""

    apartment: str
    """Key of the apartment to which the bill belongs."""

    settlement_year: int
    """Year of the settlement period covered by the bill."""

    settlement_month: int
    """Month (1-12) of the settlement period covered by the bill."""

    type: str
    """Bill category (e.g., `'electricity'`, `'rent'`, `'internet'`)."""

    @staticmethod
    def from_json_file(file_path: str) -> List["Bill"]:
        """Load bills from a JSON file.

        Args:
        ----
            file_path (str): Path to the bills JSON file.

        Returns:
        -------
            List[Bill]: List of `Bill` objects.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of bills"
        return [Bill(**bill) for bill in data]


class ApartmentSettlement(BaseModel):
    """An apartment settlement model representing the financial summary for a given month and year."""

    key: str
    """Unique settlement key (formatted as `'{apartment}-{year}-{month}'`)."""

    apartment: str
    """Key of the apartment being settled."""

    month: int
    """Settlement month (1-12)."""

    year: int
    """Settlement year."""

    total_due_pln: float
    """Total bill costs due for the apartment in PLN."""

    total_transfers_pln: float = 0.0
    """Sum of transfers received for the apartment in PLN."""

    balance_pln: float = 0.0
    """Net settlement balance in PLN."""


class TenantSettlement(BaseModel):
    """A tenant settlement model representing the financial summary for a tenant in a given period."""

    tenant: str
    """Full name of the tenant."""

    apartment_settlement: str
    """Key of the parent `ApartmentSettlement`."""

    month: int
    """Settlement month (1-12)."""

    year: int
    """Settlement year."""

    total_due_pln: float
    """Tenant's share of apartment bill costs in PLN."""

    total_transfers_pln: float = 0.0
    """Sum of transfers paid by the tenant in PLN."""

    balance_pln: float = 0.0
    """Tenant's net settlement balance in PLN."""


class ApartmentEvent(BaseModel):
    """An apartment event model representing a maintenance issue or incident in an apartment."""

    date: str
    """Date when the event was reported (`YYYY-MM-DD`)."""

    apartment: str
    """Key of the apartment where the event occurred."""

    amount_pln: float | None = None
    """Optional estimated or actual repair cost in PLN."""

    tenant: str | None = None
    """Optional key of the tenant associated with the event."""

    description: str
    """Short description of the reported event or issue."""

    solved: bool = False
    """Whether the issue has been resolved."""

    @staticmethod
    def from_json_file(file_path: str) -> List["ApartmentEvent"]:
        """Load apartment events from a JSON file.

        Args:
        ----
            file_path (str): Path to the apartment events JSON file.

        Returns:
        -------
            List[ApartmentEvent]: List of `ApartmentEvent` objects.
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of apartment events"
        return [ApartmentEvent(**event) for event in data]
