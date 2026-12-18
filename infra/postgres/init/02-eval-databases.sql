-- Runs once, when the Postgres volume is empty. The evals use these (make eval-db).
CREATE DATABASE blossom_eval_core;
CREATE DATABASE blossom_eval_ops;
CREATE DATABASE blossom_eval_agents;
