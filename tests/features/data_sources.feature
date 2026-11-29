@data_sources @data_driven
Feature: Test data from multiple sources
  The framework reads test data through one interface, so the very same
  scenario can be driven by an Excel workbook, a relational database or Redis.
  Each Examples block is tagged with its source; scenarios for a source that
  is not reachable are skipped locally and fail in CI.

  Background:
    Given I am on the login page

  @smoke @severity_critical
  Scenario Outline: Sign in with the "<user>" user stored in <source>
    When I log in as the "<user>" user from "<source>"
    Then I should be redirected to the products page
    And the header should greet the user's display name

    @excel
    Examples: Excel workbook
      | source | user     |
      | excel  | standard |
      | excel  | premium  |

    @database
    Examples: Relational database (SQLite locally, PostgreSQL in CI)
      | source   | user     |
      | database | standard |
      | database | premium  |

    @redis
    Examples: Redis key-value store
      | source | user     |
      | redis  | standard |
      | redis  | premium  |

  @regression @severity_normal
  Scenario Outline: The locked account from <source> is rejected
    When I log in as the "locked" user from "<source>"
    Then I should see the login error "This account has been locked. Please contact support."

    @excel
    Examples: Excel
      | source |
      | excel  |

    @database
    Examples: Database
      | source   |
      | database |

    @redis
    Examples: Redis
      | source |
      | redis  |
