Feature: Legacy export
  Scenario: I export a CSV
    Given 2 orders
    When I export them
    Then I get a CSV file with 2 rows
