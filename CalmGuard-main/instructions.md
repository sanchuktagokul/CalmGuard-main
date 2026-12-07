# Meltdown Prevention Wearable System --- Technical Specification

## Overview

We are building a wearable meltdown-prevention system for autistic
children.\
This is a hardware-first sensory regulation and emergency safety product
--- not a therapy or productivity platform.

The system consists of: - Smart Adaptive Earplugs (noise detection +
ANC + soothing audio) - Wristband (HR + HRV monitoring + manual help
trigger) - Guardian Web Dashboard (monitoring + alerts + GPS tracking)

Core loop: Detect elevated stress → activate calming protocol → escalate
if needed → notify guardian.

------------------------------------------------------------------------

# Hardware Components

## 1. Smart Adaptive Earplugs

-   Real-time ambient noise detection via embedded microphones
-   Low-latency Active Noise Cancellation (ANC)
-   Optional soothing audio playback when triggered
-   Immediate response to rising noise levels
-   Battery-efficient, low-latency DSP processing

## 2. Wristband

-   Continuous heart rate monitoring
-   HRV (Heart Rate Variability) calculation
-   Manual "I need help" trigger button
-   Battery monitoring
-   Secure device pairing capability

------------------------------------------------------------------------

# Tech Stack

## Frontend

-   HTML (semantic, minimal structure)
-   Vanilla CSS (accessible, low stimulation design)
-   Vanilla JavaScript (no frameworks)

## Backend

-   Python Flask (REST API architecture)
-   Modular service structure
-   JSON-based communication
-   JWT or session-based authentication
-   GPS integration
-   Secure device communication

------------------------------------------------------------------------

# System Architecture

## 1. Hardware Signal Layer

-   Noise input stream
-   Heart rate data stream
-   HRV calculation logic
-   Threshold comparison engine

## 2. Stress Evaluation Engine

-   Personalized baseline calibration per child
-   Rolling HR + HRV smoothing
-   Stress states:
    -   Green (baseline)
    -   Yellow (elevated)
    -   Red (critical)
-   Cooldown logic to prevent alert spam
-   False positive filtering

## 3. Calming Protocol Controller

-   Trigger ANC mode
-   Trigger soothing audio
-   Escalation timer
-   Stop/reset conditions

## 4. Alert & Escalation Service

-   Level 1: Local calming response
-   Level 2: Guardian notification
-   Level 3: Emergency alert with GPS
-   Alert history logging
-   Rate limiting

## 5. Location Service

-   Live GPS tracking
-   Geofencing support
-   Secure storage
-   Emergency location snapshot

------------------------------------------------------------------------

# API Structure (Flask)

-   POST /api/device/register\
-   POST /api/device/data\
-   GET /api/child/status\
-   GET /api/guardian/dashboard\
-   POST /api/alert/acknowledge\
-   GET /api/location/live\
-   POST /api/help/manual-trigger

All endpoints must be stateless and secure.

------------------------------------------------------------------------

# Web Platform Structure

## Public Pages

### Landing Page

-   Product explanation
-   How it works (3-step breakdown)
-   Safety emphasis
-   CTA (Login / Register)

### Login Page

-   Guardian login
-   Password reset
-   Device pairing option

### Registration Page

-   Guardian account creation
-   Child profile setup
-   Device pairing via unique ID

------------------------------------------------------------------------

# Authenticated Guardian Dashboard

## Layout

### Top Navigation

-   Child selector
-   Live status indicator (Green/Yellow/Red)
-   Battery indicator
-   Logout

### Sidebar

-   Overview
-   Live Monitoring
-   Alerts
-   Location
-   Settings

------------------------------------------------------------------------

## Overview Page

-   Live heart rate
-   HRV value
-   Stress state color block
-   Ambient noise level
-   Current system mode
-   Last alert timestamp

------------------------------------------------------------------------

## Live Monitoring Page

-   Real-time HR graph
-   HRV trend graph
-   Noise level graph
-   Stress classification indicator
-   Live event log

------------------------------------------------------------------------

## Alerts Page

-   Alert history list
-   Type (Yellow/Red/Critical)
-   Timestamp
-   Location at alert time
-   Guardian acknowledgment status

------------------------------------------------------------------------

## Location Page

-   Live map view
-   GPS marker
-   Last known location timestamp
-   Safe zone creation (radius-based)

------------------------------------------------------------------------

## Settings Page

-   Stress sensitivity calibration
-   Baseline recalibration
-   Alert thresholds
-   Emergency contacts
-   Soothing audio selection
-   Device battery status
-   Firmware version

------------------------------------------------------------------------

# Child Interface (Minimal)

-   Status color indicator
-   "I need help" button
-   Optional calming toggle

No additional UI complexity.

------------------------------------------------------------------------

# Data Flow

1.  Hardware sends HR, HRV, noise, and battery data to backend.
2.  Backend processes stress classification.
3.  Calming protocol triggered if threshold crossed.
4.  Alerts generated if escalation conditions met.
5.  Frontend receives updates via polling or WebSocket.
6.  All data stored securely with child profile linkage.

------------------------------------------------------------------------

# Database Model (High-Level)

## Tables

### Guardians

-   id
-   name
-   email
-   password_hash

### Children

-   id
-   guardian_id
-   baseline_hr
-   baseline_hrv

### DeviceData

-   id
-   child_id
-   heart_rate
-   hrv
-   noise_level
-   timestamp

### Alerts

-   id
-   child_id
-   alert_type
-   location
-   timestamp
-   acknowledged

### Locations

-   id
-   child_id
-   latitude
-   longitude
-   timestamp

------------------------------------------------------------------------

# Non-Functional Requirements

-   Low latency response
-   Battery efficiency
-   Offline buffering
-   Secure encrypted communication
-   Accessible low-stimulation UI
-   Modular backend
-   Scalable architecture
-   Prepared for future hardware iterations

------------------------------------------------------------------------

# Scope Limitations (V1)

We are NOT building: - Social coaching tools - Journaling systems -
Therapy dashboards - Executive planners - Routine schedulers

This is strictly a real-time sensory regulation and emergency safety
system.

------------------------------------------------------------------------

Design this as a production-grade hardware-backed product, not a student
project.
