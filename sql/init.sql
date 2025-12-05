-- AirMedSim Database Initialization
-- Creates tables for hospital data and simulation results

-- Enable PostGIS extension for spatial queries
CREATE EXTENSION IF NOT EXISTS postgis;

-- Hospitals table (CMS data with geocoded coordinates)
CREATE TABLE IF NOT EXISTS hospitals (
    cms_id VARCHAR(20) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    address VARCHAR(255),
    city VARCHAR(100),
    state VARCHAR(2),
    zip_code VARCHAR(10),
    county VARCHAR(100),
    phone VARCHAR(20),
    type VARCHAR(100),
    ownership VARCHAR(100),
    has_emergency BOOLEAN DEFAULT true,
    rating FLOAT,
    total_beds INTEGER,
    trauma_level VARCHAR(10),
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    location GEOGRAPHY(POINT, 4326),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- GIST index for spatial queries on location column
CREATE INDEX IF NOT EXISTS idx_hospitals_location_gist ON hospitals USING GIST (location);
-- B-tree index for lat/lon columns (kept for backward compatibility)
CREATE INDEX IF NOT EXISTS idx_hospitals_location ON hospitals (latitude, longitude);
CREATE INDEX IF NOT EXISTS idx_hospitals_type ON hospitals (type);
CREATE INDEX IF NOT EXISTS idx_hospitals_city ON hospitals (city);

-- Simulation runs table
CREATE TABLE IF NOT EXISTS simulation_runs (
    id SERIAL PRIMARY KEY,
    config_name VARCHAR(100) NOT NULL,
    dispatch_strategy VARCHAR(50) NOT NULL,
    duration_hours INTEGER NOT NULL,
    warm_up_hours INTEGER NOT NULL,
    replications INTEGER NOT NULL,
    random_seed INTEGER,
    config_json JSONB NOT NULL,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    status VARCHAR(20) DEFAULT 'running' CHECK (status IN ('running', 'completed', 'failed'))
);

CREATE INDEX IF NOT EXISTS idx_simulation_runs_status ON simulation_runs (status);
CREATE INDEX IF NOT EXISTS idx_simulation_runs_completed ON simulation_runs (completed_at);

-- Simulation results summary
CREATE TABLE IF NOT EXISTS simulation_results (
    id SERIAL PRIMARY KEY,
    run_id INTEGER REFERENCES simulation_runs(id) ON DELETE CASCADE,
    total_requests INTEGER NOT NULL,
    completed_transfers INTEGER NOT NULL,
    avg_wait_time_minutes FLOAT,
    avg_transport_time_minutes FLOAT,
    median_wait_time_minutes FLOAT,
    median_transport_time_minutes FLOAT,
    results_json JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_simulation_results_run_id ON simulation_results (run_id);

-- Transfer events table (for detailed analysis)
CREATE TABLE IF NOT EXISTS transfer_events (
    id SERIAL PRIMARY KEY,
    run_id INTEGER REFERENCES simulation_runs(id) ON DELETE CASCADE,
    transfer_id VARCHAR(50),  -- Nullable: some events occur before transfer is created
    event_type VARCHAR(50) NOT NULL,
    timestamp FLOAT NOT NULL,
    from_hospital_id VARCHAR(20) REFERENCES hospitals(cms_id),
    to_hospital_id VARCHAR(20) REFERENCES hospitals(cms_id),
    ambulance_id VARCHAR(50),
    patient_priority VARCHAR(20),
    event_data JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_transfer_events_run_id ON transfer_events (run_id);
CREATE INDEX IF NOT EXISTS idx_transfer_events_type ON transfer_events (event_type);
CREATE INDEX IF NOT EXISTS idx_transfer_events_timestamp ON transfer_events (timestamp);

-- Distance matrix table (precomputed routes between hospitals)
CREATE TABLE IF NOT EXISTS distance_matrix (
    from_hospital_id VARCHAR(20) REFERENCES hospitals(cms_id) ON DELETE CASCADE,
    to_hospital_id VARCHAR(20) REFERENCES hospitals(cms_id) ON DELETE CASCADE,
    distance_km FLOAT NOT NULL,
    duration_minutes FLOAT NOT NULL,
    route_geometry JSONB,
    computed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (from_hospital_id, to_hospital_id)
);

CREATE INDEX IF NOT EXISTS idx_distance_matrix_from ON distance_matrix (from_hospital_id);
CREATE INDEX IF NOT EXISTS idx_distance_matrix_to ON distance_matrix (to_hospital_id);
