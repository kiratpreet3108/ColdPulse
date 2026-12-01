output "fridge_state_table" {
  value = aws_dynamodb_table.fridge_state.name
}

output "readings_table" {
  value = aws_dynamodb_table.readings.name
}

output "incidents_table" {
  value = aws_dynamodb_table.incidents.name
}
