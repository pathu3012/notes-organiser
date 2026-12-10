document.addEventListener("DOMContentLoaded", function () {
    var boxes = document.querySelectorAll(".show-password");

    boxes.forEach(function (box) {
        box.addEventListener("change", function () {
            var form = box.closest("form");
            var fields = form.querySelectorAll("input.pw-field");

            fields.forEach(function (field) {
                field.type = box.checked ? "text" : "password";
            });
        });
    });
});


