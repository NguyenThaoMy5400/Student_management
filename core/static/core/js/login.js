
const passwordInput = document.getElementById("password");
const togglePassword = document.getElementById("togglePassword");
const eyeIcon = document.getElementById("eyeIcon");

if (passwordInput && togglePassword && eyeIcon) {
    togglePassword.addEventListener("click", function () {

        const isPassword =
            passwordInput.type === "password";

        passwordInput.type = isPassword
            ? "text"
            : "password";

        togglePassword.setAttribute(
            "aria-label",
            isPassword ? "Ẩn mật khẩu" : "Hiện mật khẩu"
        );

        if (isPassword) {
            eyeIcon.innerHTML = `
                <path d="M3 3L21 21"/>
                <path d="M10.6 10.6A2 2 0 0 0 13.4 13.4"/>
                <path d="M9.9 5.2A10.5 10.5 0 0 1 12 5
                    C18.4 5 22 12 22 12
                    S20.5 14.9 18 16.5"/>
                <path d="M6.6 6.6C3.6 8.5 2 12 2 12
                    S5.6 19 12 19
                    C13.2 19 14.3 18.8 15.3 18.3"/>
            `;
        } else {
            eyeIcon.innerHTML = `
                <path d="M2 12s3.6-7 10-7
                    10 7 10 7-3.6 7-10 7
                    -10-7-10-7Z"/>
                <circle cx="12" cy="12" r="3"/>
            `;
        }
    });
}
