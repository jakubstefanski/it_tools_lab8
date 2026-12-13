"""Manager module for handling apartment rental management operations."""

from datetime import datetime
from typing import List

from src.models import (
    Apartment,
    ApartmentEvent,
    ApartmentSettlement,
    Bill,
    Parameters,
    Tenant,
    TenantBlacklistEntry,
    TenantSettlement,
    Transfer,
)


class Manager:
    """Manager class responsible for loading data and providing business operations.

    Coordinates apartments, tenants, transfers, bills, blacklist entries,
    and apartment events loaded from JSON data sources.
    """

    def __init__(self, parameters: Parameters):
        """Initialize the manager and load primary data from JSON files.

        Args:
        ----
            parameters (Parameters): Configuration object with JSON file paths and limits.
        """
        self.parameters: Parameters = parameters
        """Configuration parameters with paths to JSON files and transfer limits."""

        self.apartments: dict[str, Apartment] = {}
        """Dictionary mapping apartment keys to `Apartment` instances."""

        self.tenants: dict[str, Tenant] = {}
        """Dictionary mapping tenant keys to `Tenant` instances."""

        self.transfers: list[Transfer] = []
        """List of all financial transfers recorded in the system."""

        self.bills: list[Bill] = []
        """List of all apartment bills loaded from the bills JSON file."""

        self.tenants_blacklist: list[TenantBlacklistEntry] = []
        """List of blacklist entries describing flagged tenants and reasons."""

        self.apartment_events: list[ApartmentEvent] = []
        """List of apartment events loaded on demand via `load_additional_data`."""

        self.load_data()

    def load_data(self):
        """Load primary datasets (apartments, tenants, transfers, bills, blacklist) from JSON files."""
        self.apartments = Apartment.from_json_file(self.parameters.apartments_json_path)
        self.tenants = Tenant.from_json_file(self.parameters.tenants_json_path)
        self.transfers = Transfer.from_json_file(self.parameters.transfers_json_path)
        self.bills = Bill.from_json_file(self.parameters.bills_json_path)
        self.tenants_blacklist = TenantBlacklistEntry.from_json_file(
            self.parameters.tenants_blacklist_json_path
        )

    def load_additional_data(self):
        """Load additional datasets such as apartment events from JSON files."""
        self.apartment_events = ApartmentEvent.from_json_file(
            self.parameters.apartment_events_json_path
        )

    def generate_apartment_events_report(
        self, apartment_key: str, only_unsolved: bool = True
    ) -> List[ApartmentEvent]:
        """Generate a report of apartment events for a given apartment key.

        Args:
        ----
            apartment_key (str): Unique key identifying the apartment.
            only_unsolved (bool): If `True`, include only unresolved events. Defaults to `True`.

        Returns:
        -------
            List[ApartmentEvent]: Matching events for the specified apartment.

        Raises:
        ------
            ValueError: If `apartment_key` does not exist in `self.apartments`.
        """
        if apartment_key not in self.apartments:
            raise ValueError("Apartment key does not exist")
        return [
            event
            for event in self.apartment_events
            if event.apartment == apartment_key
            and (not event.solved or not only_unsolved)
        ]

    def check_tenants_apartment_keys(self) -> bool:
        """Check if all tenants reference valid apartment keys present in `self.apartments`.

        Returns:
        -------
            bool: `True` if every tenant's apartment key exists, `False` otherwise.
        """
        for tenant in self.tenants.values():
            if tenant.apartment not in self.apartments:
                return False
        return True

    def get_apartment(self, apartment_key: str) -> Apartment | None:
        """Retrieve an apartment by its unique key.

        Args:
        ----
            apartment_key (str): Unique key identifying the apartment.

        Returns:
        -------
            Apartment | None: The matching `Apartment` instance, or `None` if not found.
        """
        return self.apartments.get(apartment_key, None)

    def get_apartment_costs(
        self, apartment_key: str, year: int = None, month: int = None
    ) -> float | None:
        """Calculate total bill costs for an apartment, optionally filtered by year and month.

        Args:
        ----
            apartment_key (str): Unique key identifying the apartment.
            year (int | None): Optional settlement year filter.
            month (int | None): Optional settlement month filter (1-12).

        Returns:
        -------
            float | None: Total cost in PLN, or `None` if the apartment does not exist.

        Raises:
        ------
            ValueError: If `month` is provided and outside the 1-12 range.
        """
        if month is not None and (month < 1 or month > 12):
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = 0.0
        for bill in self.bills:
            if (
                bill.apartment == apartment_key
                and (year is None or bill.settlement_year == year)
                and (month is None or bill.settlement_month == month)
            ):
                total_cost += bill.amount_pln
        return total_cost

    def get_settlement(
        self, apartment_key: str, year: int, month: int
    ) -> ApartmentSettlement | None:
        """Build an apartment settlement for a given apartment key, year, and month.

        Args:
        ----
            apartment_key (str): Unique key identifying the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns:
        -------
            ApartmentSettlement | None: Computed settlement object, or `None` if apartment is missing.

        Raises:
        ------
            ValueError: If `month` is outside the 1-12 range.
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = self.get_apartment_costs(apartment_key, year, month)
        if total_cost is None:
            return None

        return ApartmentSettlement(
            key=f"{apartment_key}-{year}-{month}",
            apartment=apartment_key,
            year=year,
            month=month,
            total_due_pln=total_cost,
        )

    def create_tenants_settlements(
        self, apartment_settlement: ApartmentSettlement
    ) -> List[TenantSettlement] | None:
        """Split an apartment settlement equally among tenants assigned to that apartment.

        Args:
        ----
            apartment_settlement (ApartmentSettlement): Apartment settlement to divide.

        Returns:
        -------
            List[TenantSettlement] | None: Per-tenant settlements, an empty list if no tenants
            occupy the apartment, or `None` if the apartment key does not exist.

        Raises:
        ------
            ValueError: If `apartment_settlement.month` is outside the 1-12 range.
        """
        if apartment_settlement.month < 1 or apartment_settlement.month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_settlement.apartment not in self.apartments:
            return None
        tenants_in_apartment = [
            tenant
            for tenant in self.tenants.values()
            if tenant.apartment == apartment_settlement.apartment
        ]
        if not tenants_in_apartment:
            return []

        return [
            TenantSettlement(
                tenant=tenant.name,
                apartment_settlement=apartment_settlement.key,
                month=apartment_settlement.month,
                year=apartment_settlement.year,
                total_due_pln=apartment_settlement.total_due_pln
                / len(tenants_in_apartment),
            )
            for tenant in tenants_in_apartment
        ]

    def get_debtors(self, apartment_key: str, year: int, month: int) -> List[str]:
        """Identify tenants who have paid less than their due amount for a given period.

        Args:
        ----
            apartment_key (str): Unique key identifying the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns:
        -------
            List[str]: Names of tenants whose total paid transfers are below their due share.

        Raises:
        ------
            ValueError: If `month` is outside the 1-12 range.
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        output = []
        settlement = self.get_settlement(apartment_key, year, month)
        tenant_settlements = self.create_tenants_settlements(settlement)

        for tenant_settlement in tenant_settlements:
            tenant_transfers = [
                transfer
                for transfer in self.transfers
                if self.tenants[transfer.tenant].name == tenant_settlement.tenant
                and transfer.settlement_year == year
                and transfer.settlement_month == month
            ]
            total_paid = sum(
                transfer.amount_pln
                for transfer in tenant_transfers
                if transfer.settlement_year == year
                and transfer.settlement_month == month
            )
            if total_paid < tenant_settlement.total_due_pln:
                output.append(tenant_settlement.tenant)
        return output

    def calculate_tax(self, year: int, month: int, tax_rate: float) -> float:
        """Calculate rounded tax due based on total transfer income in a given month.

        Args:
        ----
            year (int): Settlement year.
            month (int): Settlement month (1-12).
            tax_rate (float): Tax rate as a decimal fraction (e.g., `0.085` for 8.5%).

        Returns:
        -------
            float: Tax amount rounded to the nearest whole PLN.
        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year and transfer.settlement_month == month
        )
        return round(total_income * tax_rate, 0)

    def check_deposits(self) -> float:
        """Compare total deposit transfers received against expected tenant deposits.

        Returns:
        -------
            float: Difference `total_deposits - total_due` in PLN (negative means shortfall).
        """
        total_deposits = 0.0
        total_due = 0.0
        for _, tenant in self.tenants.items():
            total_deposits += sum(
                transfer.amount_pln
                for transfer in self.transfers
                if self.tenants[transfer.tenant].name == tenant.name
                and transfer.type == "deposit"
            )
            total_due += tenant.deposit_pln

        return total_deposits - total_due

    def get_annual_balance(self, year: int) -> float:
        """Calculate the annual balance for a given year based on transfers and bills.

        Args:
        ----
            year (int): The year for which to calculate the balance.

        Returns:
        -------
            float: The annual balance (`total_income - total_due`) in PLN.
        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year
        )
        total_due = sum(
            bill.amount_pln for bill in self.bills if bill.settlement_year == year
        )
        return total_income - total_due

    def has_any_bills(self, apartment_key: str, year: int, month: int) -> bool:
        """Check whether an apartment has any bills recorded for a specific year and month.

        Args:
        ----
            apartment_key (str): Unique key identifying the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns:
        -------
            bool: `True` if at least one matching bill exists, `False` otherwise.

        Raises:
        ------
            ValueError: If `month` is outside 1-12 or `apartment_key` does not exist.
        """
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            raise ValueError("Apartment key does not exist")
        return any(
            bill
            for bill in self.bills
            if bill.apartment == apartment_key
            and bill.settlement_year == year
            and bill.settlement_month == month
        )

    def check_transfers_amount_range(self) -> bool:
        """Verify that every transfer amount falls within the configured min/max limits.

        Returns:
        -------
            bool: `True` if all transfers are within `[-max_refund_pln, max_transfer_pln]`.
        """
        for transfer in self.transfers:
            if (
                transfer.amount_pln > self.parameters.max_transfer_pln
                or transfer.amount_pln < -self.parameters.max_refund_pln
            ):
                return False
        return True

    def check_tenant_blacklist(self, tenant_name: str) -> bool:
        """Check if a tenant appears on the blacklist.

        Args:
        ----
            tenant_name (str): Full name of the tenant to look up.

        Returns:
        -------
            bool: `True` if the tenant is blacklisted, `False` otherwise.
        """
        return any(
            entry for entry in self.tenants_blacklist if entry.tenant == tenant_name
        )

    def check_transfers_tenant(self) -> bool:
        """Validate that all transfers reference existing tenants within agreement years.

        Returns:
        -------
            bool: `True` if every transfer has a valid tenant and settlement year within
            the tenant's agreement period, `False` otherwise.
        """
        for transfer in self.transfers:
            if transfer.tenant not in self.tenants:
                return False
            if (
                transfer.settlement_year is not None
                and transfer.settlement_month is not None
            ):
                agreement_from = self.tenants[transfer.tenant].date_agreement_from
                agreement_from = datetime.strptime(agreement_from, "%Y-%m-%d").date()
                agreement_to = self.tenants[transfer.tenant].date_agreement_to
                agreement_to = datetime.strptime(agreement_to, "%Y-%m-%d").date()
                if (transfer.settlement_year < agreement_from.year) or (
                    transfer.settlement_year > agreement_to.year
                ):
                    return False

        return True
