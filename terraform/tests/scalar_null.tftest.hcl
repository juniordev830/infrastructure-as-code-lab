run "reject_null_environment" {
  command = plan

  variables {
    environment = null
  }

  expect_failures = [var.environment]
}

run "reject_null_owner" {
  command = plan

  variables {
    owner = null
  }

  expect_failures = [var.owner]
}

run "reject_null_service_name" {
  command = plan

  variables {
    service_name = null
  }

  expect_failures = [var.service_name]
}

run "reject_null_estimated_monthly_cost_usd" {
  command = plan

  variables {
    estimated_monthly_cost_usd = null
  }

  expect_failures = [var.estimated_monthly_cost_usd]
}

run "reject_null_monthly_budget_usd" {
  command = plan

  variables {
    monthly_budget_usd = null
  }

  expect_failures = [var.monthly_budget_usd]
}

run "reject_null_forecast_months" {
  command = plan

  variables {
    forecast_months = null
  }

  expect_failures = [var.forecast_months]
}

run "reject_null_monthly_growth_rate_percent" {
  command = plan

  variables {
    monthly_growth_rate_percent = null
  }

  expect_failures = [var.monthly_growth_rate_percent]
}

run "reject_null_budget_warning_threshold_percent" {
  command = plan

  variables {
    budget_warning_threshold_percent = null
  }

  expect_failures = [var.budget_warning_threshold_percent]
}

run "reject_null_forecast_total_budget_usd" {
  command = plan

  variables {
    forecast_total_budget_usd = null
  }

  expect_failures = [var.forecast_total_budget_usd]
}
