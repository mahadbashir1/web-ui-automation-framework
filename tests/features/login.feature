@login @ui
Feature: User authentication
  As a registered shopper
  I want to sign in to QA Shop
  So that I can browse products and place orders

  Background:
    Given I am on the login page

  @smoke @severity_blocker @story_valid_login
  Scenario: Successful login with valid credentials
    When I log in with username "standard_user" and password "Secret@123"
    Then I should be redirected to the products page
    And the header should greet "Standard User"

  @regression @severity_critical @story_invalid_login
  Scenario Outline: Login is rejected for invalid input - <case>
    When I log in with username "<username>" and password "<password>"
    Then I should see the login error "<error>"
    And I should be on the login page

    Examples: Missing fields
      | case             | username      | password   | error                |
      | empty username   |               | Secret@123 | Username is required |
      | empty password   | standard_user |            | Password is required |

    Examples: Wrong credentials
      | case             | username      | password   | error                        |
      | wrong password   | standard_user | wrong-pass | Invalid username or password |
      | unknown user     | ghost_user    | Secret@123 | Invalid username or password |

  @regression @data_driven @excel @severity_critical @story_invalid_login
  Scenario: Every invalid credential set in the Excel workbook is rejected
    When I attempt to log in with every credential set in the "invalid_logins" sheet
    Then each attempt should show its expected error message

  @regression @severity_critical @story_locked_account
  Scenario: A locked-out user cannot sign in
    When I log in with username "locked_out_user" and password "Secret@123"
    Then I should see the login error "This account has been locked. Please contact support."

  @regression @severity_normal @story_logout
  Scenario: A signed-in user can log out
    Given I am logged in as the "standard" user
    When I log out
    Then I should see the "logout" message
    And I should be on the login page

  @regression @security @severity_critical
  Scenario Outline: Protected page "<page>" redirects anonymous users to the login page
    When I navigate directly to the <page> page
    Then I should be on the login page

    Examples:
      | page     |
      | products |
      | cart     |
      | checkout |
