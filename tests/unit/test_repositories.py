"""Unit tests for the repository pattern implementation."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from airmedsim.data.repositories import (
    BaseRepository,
    HospitalRepository,
    SimulationRepository,
    TransferRepository,
    RoutingRepository,
    AmbulanceRepository,
)


class TestBaseRepository:
    """Test BaseRepository class."""

    def test_base_repository_init(self) -> None:
        """Test BaseRepository initialization with engine."""
        mock_engine = MagicMock()
        repo = BaseRepository(mock_engine)

        assert repo.engine == mock_engine
        assert repo.logger is not None

    @pytest.mark.asyncio
    async def test_execute_query(self) -> None:
        """Test execute_query method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.fetchall.return_value = [("row1",), ("row2",)]

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect = MagicMock(return_value=mock_conn)

        # Use async context manager mock
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = BaseRepository(mock_engine)
        result = await repo.execute_query("SELECT 1", {"param": "value"})

        assert result == [("row1",), ("row2",)]

    @pytest.mark.asyncio
    async def test_execute_scalar(self) -> None:
        """Test execute_scalar method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 42

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = BaseRepository(mock_engine)
        result = await repo.execute_scalar("SELECT COUNT(*)")

        assert result == 42


class TestHospitalRepository:
    """Test HospitalRepository class."""

    def test_hospital_repository_inherits_base(self) -> None:
        """Test HospitalRepository inherits from BaseRepository."""
        assert issubclass(HospitalRepository, BaseRepository)

    def test_hospital_repository_init(self) -> None:
        """Test HospitalRepository initialization."""
        mock_engine = MagicMock()
        repo = HospitalRepository(mock_engine)

        assert repo.engine == mock_engine

    @pytest.mark.asyncio
    async def test_get_hospital_count(self) -> None:
        """Test get_hospital_count method."""
        mock_engine = MagicMock()
        mock_conn = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10

        mock_conn.execute = AsyncMock(return_value=mock_result)
        mock_engine.connect.return_value.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_engine.connect.return_value.__aexit__ = AsyncMock(return_value=None)

        repo = HospitalRepository(mock_engine)
        count = await repo.get_hospital_count()

        assert count == 10


class TestSimulationRepository:
    """Test SimulationRepository class."""

    def test_simulation_repository_inherits_base(self) -> None:
        """Test SimulationRepository inherits from BaseRepository."""
        assert issubclass(SimulationRepository, BaseRepository)

    def test_simulation_repository_init(self) -> None:
        """Test SimulationRepository initialization."""
        mock_engine = MagicMock()
        repo = SimulationRepository(mock_engine)

        assert repo.engine == mock_engine


class TestTransferRepository:
    """Test TransferRepository class."""

    def test_transfer_repository_inherits_base(self) -> None:
        """Test TransferRepository inherits from BaseRepository."""
        assert issubclass(TransferRepository, BaseRepository)

    def test_transfer_repository_init(self) -> None:
        """Test TransferRepository initialization."""
        mock_engine = MagicMock()
        repo = TransferRepository(mock_engine)

        assert repo.engine == mock_engine

    @pytest.mark.asyncio
    async def test_save_transfer_events_empty(self) -> None:
        """Test save_transfer_events with empty list."""
        mock_engine = MagicMock()
        repo = TransferRepository(mock_engine)

        # Should return 0 for empty events list
        count = await repo.save_transfer_events(run_id=1, events=[])
        assert count == 0


class TestRoutingRepository:
    """Test RoutingRepository class."""

    def test_routing_repository_inherits_base(self) -> None:
        """Test RoutingRepository inherits from BaseRepository."""
        assert issubclass(RoutingRepository, BaseRepository)

    def test_routing_repository_init(self) -> None:
        """Test RoutingRepository initialization."""
        mock_engine = MagicMock()
        repo = RoutingRepository(mock_engine)

        assert repo.engine == mock_engine


class TestAmbulanceRepository:
    """Test AmbulanceRepository class."""

    def test_ambulance_repository_inherits_base(self) -> None:
        """Test AmbulanceRepository inherits from BaseRepository."""
        assert issubclass(AmbulanceRepository, BaseRepository)

    def test_ambulance_repository_init(self) -> None:
        """Test AmbulanceRepository initialization."""
        mock_engine = MagicMock()
        repo = AmbulanceRepository(mock_engine)

        assert repo.engine == mock_engine


class TestRepositoryImports:
    """Test that all repositories can be imported correctly."""

    def test_import_from_repositories_package(self) -> None:
        """Test importing all repositories from the package."""
        from airmedsim.data.repositories import (
            BaseRepository,
            HospitalRepository,
            SimulationRepository,
            TransferRepository,
            RoutingRepository,
            AmbulanceRepository,
        )

        # All should be classes
        assert isinstance(BaseRepository, type)
        assert isinstance(HospitalRepository, type)
        assert isinstance(SimulationRepository, type)
        assert isinstance(TransferRepository, type)
        assert isinstance(RoutingRepository, type)
        assert isinstance(AmbulanceRepository, type)

    def test_all_exports(self) -> None:
        """Test that __all__ contains expected exports."""
        from airmedsim.data import repositories

        expected = {
            "BaseRepository",
            "HospitalRepository",
            "SimulationRepository",
            "TransferRepository",
            "RoutingRepository",
            "AmbulanceRepository",
        }

        assert set(repositories.__all__) == expected


class TestDatabaseFacade:
    """Test AirMedSimDatabase facade delegates to repositories."""

    def test_database_creates_repositories(self) -> None:
        """Test that AirMedSimDatabase creates all repositories on init."""
        with patch.dict("os.environ", {"DATABASE_URL": "postgresql://test"}):
            with patch(
                "airmedsim.data.database.create_async_engine"
            ) as mock_create_engine:
                mock_engine = MagicMock()
                mock_create_engine.return_value = mock_engine

                from airmedsim.data.database import AirMedSimDatabase

                db = AirMedSimDatabase()

                # Verify all repositories are created
                assert hasattr(db, "hospitals")
                assert hasattr(db, "simulations")
                assert hasattr(db, "transfers")
                assert hasattr(db, "routing")
                assert hasattr(db, "ambulances")

                # Verify they are correct types
                assert isinstance(db.hospitals, HospitalRepository)
                assert isinstance(db.simulations, SimulationRepository)
                assert isinstance(db.transfers, TransferRepository)
                assert isinstance(db.routing, RoutingRepository)
                assert isinstance(db.ambulances, AmbulanceRepository)

    def test_database_delegates_get_hospital_count(self) -> None:
        """Test that get_hospital_count delegates to hospital repository."""
        with patch.dict("os.environ", {"DATABASE_URL": "postgresql://test"}):
            with patch(
                "airmedsim.data.database.create_async_engine"
            ) as mock_create_engine:
                mock_engine = MagicMock()
                mock_create_engine.return_value = mock_engine

                from airmedsim.data.database import AirMedSimDatabase

                db = AirMedSimDatabase()

                # Mock the hospital repository method
                db.hospitals.get_hospital_count = AsyncMock(return_value=25)

                # Call through the facade
                import asyncio

                result = asyncio.get_event_loop().run_until_complete(
                    db.get_hospital_count()
                )

                assert result == 25
                db.hospitals.get_hospital_count.assert_called_once()
