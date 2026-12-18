-- Runs once, when the Postgres volume is empty.
-- Roles and grants come with the migrations (build step 2).
CREATE DATABASE blossom_core;
CREATE DATABASE blossom_ops;
CREATE DATABASE blossom_agents;
