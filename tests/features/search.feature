@search @ui
Feature: Product search, filtering and sorting
  As a shopper
  I want to find products quickly
  So that I can buy what I need without browsing the whole catalogue

  Background:
    Given I am logged in as the "standard" user

  @smoke @severity_critical @story_search
  Scenario: Search for a product by its exact name
    When I search for "Yoga Mat"
    Then the result count should be 1
    And the search results should contain "Yoga Mat"

  @regression @severity_normal @story_search
  Scenario Outline: Search matches names and descriptions - "<term>"
    When I search for "<term>"
    Then the result count should be <count>
    And the search results should contain "<product>"

    Examples:
      | term      | count | product                              |
      | headphone | 1     | Wireless Noise-Cancelling Headphones |
      | usb       | 2     | LED Desk Lamp                        |
      | PYTEST    | 1     | Python Testing with pytest           |

  @regression @data_driven @excel @severity_normal @story_search
  Scenario Outline: Search terms maintained in Excel - <key>
    When I search using the "<key>" search term from the Excel workbook
    Then the results should match the expectations for that search term

    Examples:
      | key               |
      | exact_name        |
      | partial_word      |
      | case_insensitive  |
      | description_match |
      | no_match          |

  @regression @severity_minor @story_search
  Scenario: Searching for an unknown product shows an empty state
    When I search for "flux capacitor"
    Then the result count should be 0
    And I should see the "no_results" message

  @regression @data_driven @csv @severity_normal @story_filter
  Scenario Outline: Filter the catalogue by the <category> category
    When I filter products by the "<category>" category
    Then only "<category>" products should be listed
    And the number of products should match the "<category>" row in the categories CSV

    Examples:
      | category    |
      | Electronics |
      | Books       |
      | Home        |
      | Sports      |

  @regression @severity_normal @story_sort
  Scenario Outline: Sort products by <field> in <direction> order
    When I sort products by "<field> <direction>"
    Then the products should be sorted by <field> in <direction> order

    Examples:
      | field | direction  |
      | name  | ascending  |
      | name  | descending |
      | price | ascending  |
      | price | descending |

  @regression @database @data_driven @severity_critical @story_catalogue
  Scenario: Product names and prices in the UI match the catalogue database
    Then every product shown should match the "products_catalog" table
