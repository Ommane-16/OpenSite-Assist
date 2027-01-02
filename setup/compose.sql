-- Run by the Compose `setup` service: roles and grants, then role passwords from the environment.
\set ON_ERROR_STOP 1
\ir bootstrap.sql
\getenv migrator_password MIGRATOR_PASSWORD
\getenv app_password APP_PASSWORD
\getenv operator_password OPERATOR_PASSWORD
ALTER ROLE migrator PASSWORD :'migrator_password';
ALTER ROLE app PASSWORD :'app_password';
ALTER ROLE operator PASSWORD :'operator_password';
