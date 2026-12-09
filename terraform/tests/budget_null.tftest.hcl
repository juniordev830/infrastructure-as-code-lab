run "omitted_controls_are_advisory" {
  command = plan

  variables {
    estimated_monthly_cost_usd = 125
    monthly_budget_usd         = 100
    forecast_total_budget_usd  = 300
  }

  assert {
    condition = (
      !output.budget_summary.enforcement_enabled &&
      !output.forecast_risk_summary.enforcement_enabled &&
      !output.forecast_total_budget_summary.enforcement_enabled
    )
    error_message = "Omitted budget controls must remain advisory."
  }
}

run "reject_null_initial_budget_control" {
  command = plan

  variables {
    enforce_budget_limit = null
  }

  expect_failures = [var.enforce_budget_limit]
}

run "reject_null_monthly_forecast_control" {
  command = plan

  variables {
    enforce_forecast_budget_limit = null
  }

  expect_failures = [var.enforce_forecast_budget_limit]
}

run "reject_null_total_forecast_control" {
  command = plan

  variables {
    enforce_forecast_total_budget = null
  }

  expect_failures = [var.enforce_forecast_total_budget]
}
