# One process, several threads: a visitor waiting for a preview or PDF no longer blocks everyone else.
# Keep a single worker, because test-report jobs are held in memory.
workers = 1
worker_class = "gthread"
threads = 8
timeout = 120
