"use strict";

document.addEventListener("DOMContentLoaded", () => {
  const calendarNode = document.getElementById("spend-calendar");
  if (!calendarNode || !window.FullCalendar) return;
  const calendar = new FullCalendar.Calendar(calendarNode, {
    initialView: "dayGridMonth", height: "auto", firstDay: 1,
    headerToolbar: { left: "prev,next today", center: "title", right: "dayGridMonth,listMonth" },
    events: "/api/calendar",
    eventClick(info) {
      const modal = document.getElementById("event-modal");
      const props = info.event.extendedProps;
      document.getElementById("event-title").textContent = info.event.title;
      document.getElementById("event-date").textContent = info.event.start.toLocaleDateString(undefined, { dateStyle: "full" });
      document.getElementById("event-description").textContent = props.description || "No description";
      document.getElementById("event-payment").textContent = `Paid by ${props.payment}`;
      modal.hidden = false;
    }
  });
  calendar.render();
  const modal = document.getElementById("event-modal");
  document.getElementById("close-event-modal").addEventListener("click", () => { modal.hidden = true; });
  modal.addEventListener("click", (event) => { if (event.target === modal) modal.hidden = true; });
});
