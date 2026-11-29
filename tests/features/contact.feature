@contact @ui @forms
Feature: Contact form
  As a visitor
  I want to send a message to customer support
  So that I can get help with my questions or orders

  Background:
    Given I am on the contact page

  @smoke @severity_critical @story_contact_submit
  Scenario: Submit the contact form with valid details
    When I fill in the contact form with:
      | field      | value                                          |
      | name       | Ali Hassan                                     |
      | email      | ali.hassan@example.com                         |
      | subject    | Order support                                  |
      | message    | Please change the delivery address of my order. |
      | newsletter | yes                                            |
    And I submit the contact form
    Then I should see a contact confirmation for "Ali Hassan"
    And a message reference number should be shown
    And the newsletter confirmation should be shown

  @regression @redis @data_driven @severity_normal @story_contact_submit
  Scenario Outline: Submit the "<key>" contact message stored in Redis
    When I fill in the contact form with the "<key>" message from "redis"
    And I submit the contact form
    Then I should see a contact confirmation for the sender
    And the newsletter confirmation should be <newsletter>

    Examples:
      | key      | newsletter |
      | general  | shown      |
      | support  | hidden     |
      | feedback | shown      |

  @regression @negative @severity_normal @story_contact_validation
  Scenario Outline: Contact form validation - <field>
    When I fill in the contact form with valid details except "<field>" set to "<value>"
    And I submit the contact form
    Then the contact form should show the error "<error>" for "<field>"

    Examples:
      | field   | value     | error                                  |
      | name    | A         | Please enter your name                 |
      | email   | wrong@    | Enter a valid email address            |
      | subject |           | Please choose a subject                |
      | message | Too short | Message must be at least 20 characters |
