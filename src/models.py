"""Data models for the apartment management system."""

import json
from typing import Dict, List

from pydantic import BaseModel


class Parameters(BaseModel):
    """Configuration parameters for the apartment management system.

    Defines file paths to JSON data sources and financial validation thresholds
    used by :class:`src.manager.Manager`.

    Example:
    --------
        >>> params = Parameters(max_transfer_pln=5000.0)
        >>> params.apartments_json_path
        'data/apartments.json'
    """

    apartments_json_path: str = "data/apartments.json"
    """Path to the JSON file containing apartment definitions."""

    tenants_json_path: str = "data/tenants.json"
    """Path to the JSON file containing tenant records."""

    transfers_json_path: str = "data/transfers.json"
    """Path to the JSON file containing financial transfer records."""

    bills_json_path: str = "data/bills.json"
    """Path to the JSON file containing apartment bills."""

    tenants_blacklist_json_path: str = "data/tenants_blacklist.json"
    """Path to the JSON file containing blacklisted tenants."""

    apartment_events_json_path: str = "data/apartment_events.json"
    """Path to the JSON file containing apartment maintenance and issue events."""

    max_transfer_pln: float = 4500.0
    """Maximum allowed single incoming transfer amount in PLN."""

    max_refund_pln: float = 2500.0
    """Maximum allowed single refund amount (absolute value) in PLN."""


class Room(BaseModel):
    """A room model within an apartment.

    Example:
    --------
        >>> room = Room(name="Room 1", area_m2=14.5)
        >>> room.area_m2
        14.5
    """

    name: str
    """Human-readable name or identifier of the room."""

    area_m2: float
    """Floor area of the room in square meters."""


class Apartment(BaseModel):
    """An apartment model containing details about the apartment and its rooms.

    Example:
    --------
        >>> apartments = Apartment.from_json_file("data/apartments.json")
    """

    key: str
    """Unique identifier key of the apartment."""

    name: str
    """Display name of the apartment."""

    location: str
    """Physical address or district of the apartment."""

    area_m2: float
    """Total floor area of the apartment in square meters."""

    rooms: Dict[str, Room]
    """Dictionary mapping room keys to :class:`Room` instances."""

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Apartment"]:
        """Load apartments from a JSON file.

        Args:
        -----
            file_path (str): Path to the JSON file with apartment data.

        Returns:
        --------
            Dict[str, Apartment]: Mapping of apartment keys to ``Apartment`` instances.

        Raises:
        -------
            AssertionError: If the loaded JSON root is not a dictionary.
            FileNotFoundError: If ``file_path`` does not exist.

        Example:
        --------
            >>> apartments = Apartment.from_json_file("data/apartments.json")
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of apartments"
        return {key: Apartment(**apartment) for key, apartment in data.items()}


class Tenant(BaseModel):
    """A tenant model in the apartment management system.

    Example:
    --------
        >>> tenants = Tenant.from_json_file("data/tenants.json")
    """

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
    """Lease start date in ``YYYY-MM-DD`` format."""

    date_agreement_to: str
    """Lease end date in ``YYYY-MM-DD`` format."""

    @staticmethod
    def from_json_file(file_path: str) -> Dict[str, "Tenant"]:
        """Load tenants from a JSON file.

        Args:
        -----
            file_path (str): Path to the JSON file with tenant data.

        Returns:
        --------
            Dict[str, Tenant]: Mapping of tenant keys to ``Tenant`` instances.

        Raises:
        -------
            AssertionError: If the loaded JSON root is not a dictionary.
            FileNotFoundError: If ``file_path`` does not exist.

        Example:
        --------
            >>> tenants = Tenant.from_json_file("data/tenants.json")
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, dict), "Expected a dictionary of tenants"
        return {key: Tenant(**tenant) for key, tenant in data.items()}


class TenantBlacklistEntry(BaseModel):
    """A blacklist entry for a tenant in the apartment management system."""

    tenant: str
    """Name or identifier of the blacklisted tenant."""

    reason: str
    """Reason why the tenant was placed on the blacklist."""

    @staticmethod
    def from_json_file(file_path: str) -> List["TenantBlacklistEntry"]:
        """Load tenant blacklist entries from a JSON file.

        Args:
        -----
            file_path (str): Path to the JSON file with blacklist entries.

        Returns:
        --------
            List[TenantBlacklistEntry]: List of loaded blacklist entries.

        Raises:
        -------
            AssertionError: If the loaded JSON root is not a list.
            FileNotFoundError: If ``file_path`` does not exist.

        Example:
        --------
            >>> blacklist = TenantBlacklistEntry.from_json_file("data/tenants_blacklist.json")
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of blacklist entries"
        return [TenantBlacklistEntry(**entry) for entry in data]


class Transfer(BaseModel):
    """A transfer model representing a financial transaction in the system."""

    amount_pln: float
    """Transfer amount in PLN (negative values indicate refunds)."""

    date: str
    """Date the transfer was executed in ``YYYY-MM-DD`` format."""

    settlement_year: int | None
    """Settlement year the transfer applies to, or ``None`` if unassigned."""

    settlement_month: int | None
    """Settlement month (1-12) the transfer applies to, or ``None`` if unassigned."""

    tenant: str
    """Key of the tenant associated with this transfer."""

    type: str | None = None
    """Optional transfer category (e.g., ``"deposit"`` or ``"rent"``)."""

    @staticmethod
    def from_json_file(file_path: str) -> List["Transfer"]:
        """Load transfers from a JSON file.

        Args:
        -----
            file_path (str): Path to the JSON file with transfer records.

        Returns:
        --------
            List[Transfer]: List of ``Transfer`` instances.

        Raises:
        -------
            AssertionError: If the loaded JSON root is not a list.
            FileNotFoundError: If ``file_path`` does not exist.

        Example:
        --------
            >>> transfers = Transfer.from_json_file("data/transfers.json")
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of transfers"
        return [Transfer(**transfer) for transfer in data]


class Bill(BaseModel):
    """A bill model representing a financial obligation for an apartment."""

    amount_pln: float
    """Bill amount in PLN."""

    date_due: str
    """Payment due date in ``YYYY-MM-DD`` format."""

    apartment: str
    """Key of the apartment to which the bill applies."""

    settlement_year: int
    """Settlement year of the bill."""

    settlement_month: int
    """Settlement month (1-12) of the bill."""

    type: str
    """Category of the bill (e.g., electricity, water, internet)."""

    @staticmethod
    def from_json_file(file_path: str) -> List["Bill"]:
        """Load bills from a JSON file.

        Args:
        -----
            file_path (str): Path to the JSON file with bill records.

        Returns:
        --------
            List[Bill]: List of ``Bill`` instances.

        Raises:
        -------
            AssertionError: If the loaded JSON root is not a list.
            FileNotFoundError: If ``file_path`` does not exist.

        Example:
        --------
            >>> bills = Bill.from_json_file("data/bills.json")
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of bills"
        return [Bill(**bill) for bill in data]


class ApartmentSettlement(BaseModel):
    """Financial settlement summary for an apartment in a given month and year."""

    key: str
    """Unique settlement identifier in ``{apartment}-{year}-{month}`` format."""

    apartment: str
    """Key of the settled apartment."""

    month: int
    """Settlement month (1-12)."""

    year: int
    """Settlement year."""

    total_due_pln: float
    """Total cost due for the apartment in PLN."""

    total_transfers_pln: float = 0.0
    """Total incoming transfers received for the apartment in PLN."""

    balance_pln: float = 0.0
    """Net balance (transfers minus due amount) in PLN."""


class TenantSettlement(BaseModel):
    """Financial settlement summary for a single tenant in a given month and year."""

    tenant: str
    """Full name of the tenant."""

    apartment_settlement: str
    """Key of the parent :class:`ApartmentSettlement`."""

    month: int
    """Settlement month (1-12)."""

    year: int
    """Settlement year."""

    total_due_pln: float
    """Tenant's share of the apartment costs in PLN."""

    total_transfers_pln: float = 0.0
    """Total amount transferred by the tenant for this period in PLN."""

    balance_pln: float = 0.0
    """Tenant's net balance for this period in PLN."""


class ApartmentEvent(BaseModel):
    """An event or maintenance issue related to an apartment."""

    date: str
    """Date the event occurred in ``YYYY-MM-DD`` format."""

    apartment: str
    """Key of the apartment where the event occurred."""

    amount_pln: float | None = None
    """Optional cost associated with the event in PLN."""

    tenant: str | None = None
    """Optional key or name of the tenant involved in the event."""

    description: str
    """Description of the issue or event."""

    solved: bool = False
    """Whether the event or issue has been resolved."""

    @staticmethod
    def from_json_file(file_path: str) -> List["ApartmentEvent"]:
        """Load apartment events from a JSON file.

        Args:
        -----
            file_path (str): Path to the JSON file with apartment event records.

        Returns:
        --------
            List[ApartmentEvent]: List of ``ApartmentEvent`` instances.

        Raises:
        -------
            AssertionError: If the loaded JSON root is not a list.
            FileNotFoundError: If ``file_path`` does not exist.

        Example:
        --------
            >>> events = ApartmentEvent.from_json_file("data/apartment_events.json")
        """
        data = None
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)
        assert isinstance(data, list), "Expected a list of apartment events"
        return [ApartmentEvent(**event) for event in data]
