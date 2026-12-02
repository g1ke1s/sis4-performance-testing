"""
locustfile.py - workload model for SIS 4.

Workload model (see REPORT.md, section 2):
    GET /items       weight 6  (60 %)  - browse the list
    GET /items/[id]  weight 3  (30 %)  - open one item
    GET /slow        weight 1  (10 %)  - expensive operation (4x service time)
    think time: uniform 0.5-1.5 s (mean 1.0 s)

Run it:
    locust -f locustfile.py --host http://127.0.0.1:8000
"""
from locust import HttpUser, between, task


class PracticeUser(HttpUser):
    # Think time: a real user pauses between actions.
    wait_time = between(0.5, 1.5)

    @task(6)
    def list_items(self):
        self.client.get("/items", name="GET /items")

    @task(3)
    def view_item(self):
        self.client.get("/items/42", name="GET /items/[id]")

    @task(1)
    def slow(self):
        self.client.get("/slow", name="GET /slow")
