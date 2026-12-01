resource "aws_dynamodb_table" "fridge_state" {
  name         = "ColdPulse_FridgeState"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "fridgeId"

  attribute {
    name = "fridgeId"
    type = "S"
  }

  tags = {
    Project = "ColdPulse"
    Purpose = "Latest fridge state"
  }
}

resource "aws_dynamodb_table" "readings" {
  name         = "ColdPulse_Readings"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "fridgeId"
  range_key    = "timestamp"

  attribute {
    name = "fridgeId"
    type = "S"
  }

  attribute {
    name = "timestamp"
    type = "S"
  }

  ttl {
    attribute_name = "ttlEpoch"
    enabled        = true
  }

  tags = {
    Project = "ColdPulse"
    Purpose = "Temperature history"
  }
}

resource "aws_dynamodb_table" "incidents" {
  name         = "ColdPulse_Incidents"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "incidentId"

  attribute {
    name = "incidentId"
    type = "S"
  }

  tags = {
    Project = "ColdPulse"
    Purpose = "Temperature incidents"
  }
}
