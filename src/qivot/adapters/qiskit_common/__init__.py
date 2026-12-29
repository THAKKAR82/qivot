"""Qiskit code shared by the IBM and IQM adapters: it imports Qiskit, never a provider's
runtime or client, so it works in both environments (ADR 0014, section a)."""
