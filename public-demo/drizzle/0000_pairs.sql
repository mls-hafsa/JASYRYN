CREATE TABLE pairs (
    digest TEXT PRIMARY KEY,
    revision INTEGER NOT NULL,
    expires INTEGER NOT NULL,
    sealed TEXT NOT NULL
);
--> statement-breakpoint
CREATE INDEX pair_expiry ON pairs(expires);
--> statement-breakpoint
CREATE TABLE budgets (
    bucket TEXT PRIMARY KEY,
    expires INTEGER NOT NULL,
    used INTEGER NOT NULL
);
--> statement-breakpoint
CREATE INDEX budget_expiry ON budgets(expires);
