document.addEventListener("DOMContentLoaded", () => {
  const elTotal = document.getElementById("totalStudents");
  // optional: fetch dashboard-data if elements exist
  if (elTotal) {
    fetch("/api/dashboard-data")
      .then(r => r.json())
      .then(data => {
        document.getElementById("totalStudents").innerText = data.total_students;
        document.getElementById("totalRooms").innerText = data.total_rooms;
        document.getElementById("pendingComplaints").innerText = data.pending_complaints;
      })
      .catch(err => console.warn("dashboard-data error", err));
  }
});
