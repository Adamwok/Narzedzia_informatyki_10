"""Manager class for handling apartment management operations."""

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
    """Orchestrates loading rental data and computing settlements and reports.

    The manager loads apartments, tenants, transfers, bills, and blacklist
    entries from JSON files configured via :class:`src.models.Parameters`,
    and exposes methods for financial settlements, debtor detection, tax
    calculations, deposit verification, and data integrity checks.

    Example:
    --------
        >>> from src.models import Parameters
        >>> from src.manager import Manager
        >>> manager = Manager(Parameters())
        >>> manager.get_annual_balance(year=2024)
    """

    def __init__(self, parameters: Parameters):
        """Initialize the manager and load primary rental datasets.

        Args:
        -----
            parameters (Parameters): Configuration object containing JSON data
                file paths and financial validation limits.

        Example:
        --------
            >>> manager = Manager(Parameters())
        """
        self.parameters: Parameters = parameters
        """Configuration parameters defining data paths and amount limits."""

        self.apartments: dict[str, Apartment] = {}
        """Dictionary mapping apartment keys to :class:`src.models.Apartment` instances."""

        self.tenants: dict[str, Tenant] = {}
        """Dictionary mapping tenant keys to :class:`src.models.Tenant` instances."""

        self.transfers: List[Transfer] = []
        """List of all loaded :class:`src.models.Transfer` financial transactions."""

        self.bills: List[Bill] = []
        """List of all loaded :class:`src.models.Bill` obligations."""

        self.tenants_blacklist: List[TenantBlacklistEntry] = []
        """List of :class:`src.models.TenantBlacklistEntry` records."""

        self.apartment_events: List[ApartmentEvent] = []
        """List of :class:`src.models.ApartmentEvent` maintenance or issue records."""

        self.load_data()

    def load_data(self):
        """Load core datasets from JSON files specified in ``self.parameters``.

        Populates ``apartments``, ``tenants``, ``transfers``, ``bills``, and
        ``tenants_blacklist``.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> manager.load_data()
        """
        self.apartments = Apartment.from_json_file(self.parameters.apartments_json_path)
        self.tenants = Tenant.from_json_file(self.parameters.tenants_json_path)
        self.transfers = Transfer.from_json_file(self.parameters.transfers_json_path)
        self.bills = Bill.from_json_file(self.parameters.bills_json_path)
        self.tenants_blacklist = TenantBlacklistEntry.from_json_file(
            self.parameters.tenants_blacklist_json_path
        )

    def load_additional_data(self):
        """Load optional datasets such as apartment events from JSON files.

        Populates ``self.apartment_events`` using
        ``self.parameters.apartment_events_json_path``.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> manager.load_additional_data()
        """
        self.apartment_events = ApartmentEvent.from_json_file(
            self.parameters.apartment_events_json_path
        )

    def generate_apartment_events_report(
        self, apartment_key: str, only_unsolved: bool = True
    ) -> List[ApartmentEvent]:
        """Generate a report of apartment events for a given apartment.

        Args:
        -----
            apartment_key (str): Unique key of the apartment.
            only_unsolved (bool, optional): If ``True``, return only unresolved
                events. Defaults to ``True``.

        Returns:
        --------
            List[ApartmentEvent]: Matching apartment event records.

        Raises:
        -------
            ValueError: If ``apartment_key`` does not exist in ``self.apartments``.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> manager.load_additional_data()
            >>> events = manager.generate_apartment_events_report("A1", only_unsolved=True)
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
        """Verify that every tenant references an existing apartment key.

        Returns:
        --------
            bool: ``True`` if all tenants have valid apartment keys, ``False`` otherwise.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> manager.check_tenants_apartment_keys()
            True
        """
        for tenant in self.tenants.values():
            if tenant.apartment not in self.apartments:
                return False
        return True

    def get_apartment(self, apartment_key: str) -> Apartment | None:
        """Retrieve an apartment by its unique key.

        Args:
        -----
            apartment_key (str): Unique identifier of the apartment.

        Returns:
        --------
            Apartment | None: The matching ``Apartment`` instance, or ``None`` if not found.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> apt = manager.get_apartment("A1")
        """
        return self.apartments.get(apartment_key, None)

    def get_apartment_costs(
        self, apartment_key: str, year: int = None, month: int = None
    ) -> float | None:
        """Calculate total bill costs for an apartment, optionally filtered by period.

        Args:
        -----
            apartment_key (str): Unique identifier of the apartment.
            year (int, optional): Settlement year to filter bills. Defaults to ``None``.
            month (int, optional): Settlement month (1-12) to filter bills. Defaults to ``None``.

        Returns:
        --------
            float | None: Sum of matching bill amounts in PLN, or ``None`` if the
            apartment key does not exist.

        Raises:
        -------
            ValueError: If ``month`` is provided and outside the range 1-12.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> cost = manager.get_apartment_costs("A1", year=2024, month=1)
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
        """Build an apartment settlement for a specific month and year.

        Args:
        -----
            apartment_key (str): Unique identifier of the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns:
        --------
            ApartmentSettlement | None: Calculated settlement object, or ``None``
            if the apartment does not exist.

        Raises:
        -------
            ValueError: If ``month`` is outside the range 1-12.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> settlement = manager.get_settlement("A1", year=2024, month=1)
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
        """Split an apartment settlement equally among all tenants of that apartment.

        Args:
        -----
            apartment_settlement (ApartmentSettlement): Apartment settlement to split.

        Returns:
        --------
            List[TenantSettlement] | None: List of per-tenant settlements (empty if
            no tenants live in the apartment), or ``None`` if the apartment key is unknown.

        Raises:
        -------
            ValueError: If ``apartment_settlement.month`` is outside the range 1-12.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> settlement = manager.get_settlement("A1", year=2024, month=1)
            >>> tenant_settlements = manager.create_tenants_settlements(settlement)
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
        """Find tenants whose transfers did not cover their share of costs.

        Args:
        -----
            apartment_key (str): Unique identifier of the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns:
        --------
            List[str]: Names of tenants with unpaid balance for the given period.

        Raises:
        -------
            ValueError: If ``month`` is outside the range 1-12.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> debtors = manager.get_debtors("A1", year=2024, month=1)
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
        """Calculate monthly tax based on total incoming transfers.

        Args:
        -----
            year (int): Settlement year.
            month (int): Settlement month (1-12).
            tax_rate (float): Tax rate expressed as a decimal (e.g., ``0.085`` for 8.5%).

        Returns:
        --------
            float: Tax amount in PLN rounded to the nearest integer.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> tax = manager.calculate_tax(year=2024, month=1, tax_rate=0.085)
        """
        total_income = sum(
            transfer.amount_pln
            for transfer in self.transfers
            if transfer.settlement_year == year and transfer.settlement_month == month
        )
        return round(total_income * tax_rate, 0)

    def check_deposits(self) -> float:
        """Compare total received deposit transfers against total required deposits.

        Returns:
        --------
            float: Difference between received deposits and required deposits in PLN
            (zero or positive means deposits are fully covered).

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> deposit_diff = manager.check_deposits()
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
        """Calculate the annual financial balance for a given year.

        Subtracts total bills from total incoming transfers assigned to ``year``.

        Args:
        -----
            year (int): The year for which to calculate the balance.

        Returns:
        --------
            float: The annual balance (total income minus total bills) in PLN.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> manager.get_annual_balance(year=2024)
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
        """Check whether any bills exist for an apartment in a given month and year.

        Args:
        -----
            apartment_key (str): Unique identifier of the apartment.
            year (int): Settlement year.
            month (int): Settlement month (1-12).

        Returns:
        --------
            bool: ``True`` if at least one matching bill exists, ``False`` otherwise.

        Raises:
        -------
            ValueError: If ``month`` is outside 1-12 or ``apartment_key`` does not exist.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> manager.has_any_bills("A1", year=2024, month=1)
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
        """Validate that all transfer amounts fall within configured limits.

        Checks each transfer against ``self.parameters.max_transfer_pln`` and
        ``-self.parameters.max_refund_pln``.

        Returns:
        --------
            bool: ``True`` if all transfers are within allowed bounds, ``False`` otherwise.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> manager.check_transfers_amount_range()
            True
        """
        for transfer in self.transfers:
            if (
                transfer.amount_pln > self.parameters.max_transfer_pln
                or transfer.amount_pln < -self.parameters.max_refund_pln
            ):
                return False
        return True

    def check_tenant_blacklist(self, tenant_name: str) -> bool:
        """Check whether a tenant appears on the blacklist.

        Args:
        -----
            tenant_name (str): Name or identifier of the tenant to check.

        Returns:
        --------
            bool: ``True`` if the tenant is blacklisted, ``False`` otherwise.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> manager.check_tenant_blacklist("Jan Kowalski")
            False
        """
        return any(
            entry for entry in self.tenants_blacklist if entry.tenant == tenant_name
        )

    def check_transfers_tenant(self) -> bool:
        """Validate that all transfers reference valid tenants within lease periods.

        Returns:
        --------
            bool: ``True`` if every transfer has an existing tenant and a settlement
            year within that tenant's agreement dates, ``False`` otherwise.

        Example:
        --------
            >>> manager = Manager(Parameters())
            >>> manager.check_transfers_tenant()
            True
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
