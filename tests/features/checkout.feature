@checkout @ui
Feature: Checkout
  As a shopper with items in my cart
  I want to enter my shipping and payment details
  So that I can place an order

  @smoke @e2e @severity_blocker @story_place_order
  Scenario: Complete an order paying by credit card
    Given I am logged in as the "standard" user
    And the cart contains "Wireless Noise-Cancelling Headphones"
    When I proceed to checkout
    And I fill in the checkout form with the "card_customer" customer from "excel"
    And I place the order
    Then I should see the order confirmation
    And the order total should equal the cart total
    And the confirmation should show the customer's email
    And the cart badge should show 0

  @regression @e2e @data_driven @severity_critical @story_place_order
  Scenario Outline: Place an order with the "<customer>" customer stored in <source>
    Given I am logged in as the "standard" user
    And the cart contains "Yoga Mat"
    When I proceed to checkout
    And I fill in the checkout form with the "<customer>" customer from "<source>"
    And I place the order
    Then I should see the order confirmation
    And the payment method should be "<payment>"

    @excel
    Examples: Customers in the Excel workbook
      | source | customer         | payment          |
      | excel  | cod_customer     | Cash on delivery |
      | excel  | dynamic_customer | Credit card      |

    @database
    Examples: Customers in the database
      | source   | customer      | payment          |
      | database | card_customer | Credit card      |
      | database | cod_customer  | Cash on delivery |
      | database | us_customer   | Credit card      |

    @redis
    Examples: Customers in Redis
      | source | customer      | payment     |
      | redis  | card_customer | Credit card |

  @regression @negative @data_driven @excel @severity_normal @story_checkout_validation
  Scenario Outline: Checkout form validation - <case>
    Given I am logged in as the "standard" user
    And the cart contains "Yoga Mat"
    When I proceed to checkout
    And I fill in the checkout form with the "card_customer" customer from "excel"
    And I replace one field with the "<case>" value from the "invalid_checkout" sheet
    And I place the order
    Then the checkout form should show the expected validation error
    And I should be on the checkout page

    Examples:
      | case               |
      | missing_first_name |
      | missing_last_name  |
      | invalid_email      |
      | missing_city       |
      | short_postal_code  |
      | alpha_postal_code  |
      | short_card_number  |

  @regression @severity_minor @story_payment
  Scenario: The card number field is only shown for card payments
    Given I am logged in as the "standard" user
    And the cart contains "Yoga Mat"
    When I proceed to checkout
    And I choose to pay by "cod"
    Then the card number field should be hidden
    When I choose to pay by "card"
    Then the card number field should be visible

  @regression @database @severity_critical @story_discounts
  Scenario: Premium customers get a 10% discount
    Given I am logged in as the "premium" user from "database"
    And the cart contains "Clean Code"
    When I open the cart
    Then a premium discount of 10% should be applied
    And the cart total should equal subtotal minus discount plus shipping

  @regression @severity_normal @story_checkout_validation
  Scenario: Checkout is not available with an empty cart
    Given I am logged in as the "standard" user
    When I navigate directly to the checkout page
    Then I should be on the cart page
    And I should see the "empty_cart" message
