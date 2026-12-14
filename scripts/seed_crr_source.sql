-- Seed crr_source with representative synthetic data for backup/restore drill
-- Order matters for foreign keys
INSERT INTO organizations (id, name, status, created_at) VALUES
  ('org_alpha', 'Alpha Foundry', 'ACTIVE', NOW()),
  ('org_beta', 'Beta Processor', 'ACTIVE', NOW());
INSERT INTO actors (id, organization_id, name, role, active, created_at) VALUES
  ('act_a1', 'org_alpha', 'Alpha Admin', 'ORG_ADMIN', TRUE, NOW());
INSERT INTO locations (id, organization_id, name, address, latitude, longitude, jurisdiction, provenance, created_at) VALUES
  ('loc_a1', 'org_alpha', 'Alpha Yard', NULL, NULL, NULL, 'SA-RYD', '{}', NOW());
INSERT INTO resources (id, organization_id, resource_type, description, version, created_by, provenance, created_at) VALUES
  ('res_a1', 'org_alpha', 'HDPE', 'HDPE offcut material', 1, 'act_a1', '{}', NOW());
INSERT INTO resource_states (id, organization_id, resource_id, resource_version, state_type, quantity_value, unit, unit_registry_version, location_id, effective_at, recorded_at, created_by, provenance, quality, physical_properties, predecessor_state_ids) VALUES
  ('rst_a1', 'org_alpha', 'res_a1', 1, 'HDPE_OFFCUT', '100.000', 't', 'CRR-UNITS-0.1', 'loc_a1', NOW(), NOW(), 'act_a1', '{}', '{}', '{}', '{}');
INSERT INTO capabilities (id, organization_id, accepted_inputs, output_specifications, transformation_ids, capacity_value, unit, unit_registry_version, minimum_batch_value, location_id, operating_window_start, operating_window_end, processing_cost, certifications, regulatory_constraints, status, version, created_by, provenance, created_at, updated_at) VALUES
  ('cap_a1', 'org_alpha', '[{"state_type": "HDPE_OFFCUT"}]', '{"state_type": "HDPE_PELLET"}', '["tr_a1"]', '200.000', 't', 'CRR-UNITS-0.1', NULL, 'loc_a1', NOW(), NOW() + interval '30 days', '{"per_input_unit": {"value": "50", "currency": "SAR"}}', '[]', '{}', 'ACTIVE', 1, 'act_a1', '{}', NOW(), NOW());
INSERT INTO transformations (id, organization_id, input_specifications, output_specifications, yield_min_value, yield_target_value, yield_max_value, loss_residuals, duration_seconds, capacity_value, unit, unit_registry_version, cost_metadata, quality_effects, regulatory_requirements, eligible_capability_ids, eligible_location_ids, status, version, created_by, provenance, created_at, updated_at) VALUES
  ('tr_a1', 'org_alpha', '[{"state_type": "HDPE_OFFCUT"}]', '{"state_type": "HDPE_PELLET"}', '0.80', '0.85', '0.90', '[]', 3600, '200.000', 't', 'CRR-UNITS-0.1', '{}', '{}', '{}', '["cap_a1"]', '["loc_a1"]', 'ACTIVE', 1, 'act_a1', '{}', NOW(), NOW());
INSERT INTO demands (id, organization_id, required_state, quantity_min_value, quantity_target_value, quantity_max_value, remaining_quantity_value, unit, unit_registry_version, status, location_constraints, timing_start, timing_end, quality_requirements, pricing_constraints, certifications, regulatory_constraints, substitutions, recurrence, version, created_by, provenance, created_at, updated_at) VALUES
  ('dem_a1', 'org_alpha', 'HDPE_PELLET', '10.000', '20.000', '30.000', '30.000', 't', 'CRR-UNITS-0.1', 'ACTIVE', '{}', NOW(), NOW() + interval '30 days', '{}', '{}', '[]', '{}', '[]', '{}', 1, 'act_a1', '{}', NOW(), NOW());
