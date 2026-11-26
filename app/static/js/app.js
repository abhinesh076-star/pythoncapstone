"use strict";

// Keep the small theme and mobile navigation controls in one beginner-friendly file.
const savedTheme = localStorage.getItem("spendwise-theme");
if (savedTheme === "dark") document.body.classList.add("dark-mode");

const themeButton = document.getElementById("theme-toggle");
if (themeButton) {
  themeButton.addEventListener("click", () => {
    document.body.classList.toggle("dark-mode");
    localStorage.setItem("spendwise-theme", document.body.classList.contains("dark-mode") ? "dark" : "light");
  });
}

const menuButton = document.getElementById("menu-toggle");
const sidebar = document.getElementById("sidebar");
if (menuButton && sidebar) menuButton.addEventListener("click", () => sidebar.classList.toggle("sidebar-open"));
