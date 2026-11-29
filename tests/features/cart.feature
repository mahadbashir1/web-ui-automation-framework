@cart @ui
Feature: Shopping cart
  As a shopper
  I want to collect products in a cart
  So that I can review the cost before I check out

  Background:
    Given I am logged in as the "standard" user

  @smoke @severity_critical @story_add_to_cart
  Scenario: Add a product to the cart from the product list
    When I add "Yoga Mat" to the cart
    Then the cart badge should show 1
    And the cart should contain "Yoga Mat"

  @regression @severity_critical @story_cart_totals
  Scenario: Add several products and verify the totals
    When I add the following products to the cart:
      | product                    |
      | Clean Code                 |
      | Ceramic Coffee Mug         |
      | Portable Bluetooth Speaker |
    Then the cart badge should show 3
    And the cart subtotal should equal the sum of the line totals
    And the shipping charge should be "$5.99"
    And the cart total should equal subtotal minus discount plus shipping

  @regression @severity_normal @story_cart_totals
  Scenario: Orders of $100 or more ship for free
    When I add "Ergonomic Office Chair" to the cart
    And I open the cart
    Then the shipping charge should be "FREE"
    And the cart total should equal subtotal minus discount plus shipping

  @regression @severity_normal @story_add_to_cart
  Scenario: Add several units from the product details page
    When I open the product "LED Desk Lamp"
    And I add 3 units to the cart from the details page
    Then the cart should contain 3 units of "LED Desk Lamp"
    And the line total for "LED Desk Lamp" should be 3 times its unit price

  @regression @severity_normal @story_remove_from_cart
  Scenario: Remove the only product from the cart
    Given the cart contains "Yoga Mat"
    When I remove "Yoga Mat" from the cart
    Then I should see the "empty_cart" message
    And the cart badge should show 0
