# Predictive Supply Pipeline

An end-to-end predictive pipeline for operational supply forecasting.

This project implements a production-oriented machine learning system
designed to transform structured dispatch data into forecast-ready
analytical datasets and reproducible demand predictions.

It represents the predictive layer built on top of an operational
dispatch management system.

---

## Architecture Overview

Raw Dispatch Data  
→ Incremental Ingestion  
→ Validated & Partitioned Staging (Parquet)  
→ Feature Engineering Layer  
→ Analytical Data Mart  
→ Time-Series Forecasting  
→ Model Artifacts & BI Visualization

Key principles:

- Incremental and idempotent processing
- Strict schema validation
- Explicit data contracts
- Partitioned storage
- Reproducible modeling
- Separation between data engineering and modeling layers

---

## Repository Structure

src/ # Pipeline and system logic
data/mart/ # Analytical datasets & forecasts (sample data)
requirements.txt # Runtime dependencies
config.yaml # System configuration
dashboardBI.pbix # BI visualization example


---

## How to Run

Install dependencies:

```bash
pip install -r requirements.txt
python -m hospital_supply_ml ingest
python -m hospital_supply_ml features
python -m hospital_supply_ml forecast
```

Data Disclaimer

The datasets included in this repository are anonymized and contain
no sensitive or institutional information.

They represent structured operational consumption patterns
provided exclusively for demonstration and modeling purposes.

Related Project

This repository serves as the predictive analytics layer
for the operational dispatch system developed in:

---

(Español) Proyecto_Despachos

Pipeline Predictivo de Insumos

Sistema de machine learning orientado a la predicción
de consumo operativo de insumos.

El proyecto implementa una arquitectura incremental y reproducible
que transforma reportes estructurados en datasets analíticos
y modelos de forecast.

Características principales:

Procesamiento incremental e idempotente

Validación estricta de esquema

Almacenamiento particionado en Parquet

Ingeniería de variables separada del modelado

Forecast reproducible

Visualización en Power BI

Aviso sobre los datos

Los datasets incluidos están anonimizados y no contienen
información institucional ni datos sensibles.

Se proveen únicamente con fines demostrativos.
