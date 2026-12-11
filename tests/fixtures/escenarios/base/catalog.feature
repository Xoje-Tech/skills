# language: en
Feature: Browse the catalog
  As a shopper
  I want to browse products
  So that I can choose one

  Rule: The catalog lists every product

    @acordado
    Scenario: I see every product
      Given the catalog has 3 products
      When I open the catalog
      Then I see the 3 products with their price

    Scenario: An empty catalog says so
      Given the catalog has no products
      When I open the catalog
      Then I see "No products yet"

  Rule: I can filter by price

    Scenario Outline: I filter by a maximum price
      Given products priced 5, 15 and 25
      When I filter up to <max>
      Then I see <count> products

      Examples:
        | max | count |
        | 10  | 1     |
        | 20  | 2     |

    Scenario: A filter that matches nothing
      Given products priced 5 and 15
      When I filter up to 1
      Then I see "Nothing under 1"
