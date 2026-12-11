import Link from "next/link";

const errors: Record<string, string> = {
  invalid: "Use a password of at least 12 characters and make sure both entries match.",
  update: "The password could not be updated. The recovery link may have expired; request a new one.",
  unavailable: "Password reset is temporarily unavailable. Please try again later."
};

export default async function ResetPasswordPage({
  searchParams
}: {
  searchParams: Promise<{ error?: string }>;
}) {
  const { error } = await searchParams;
  const message = error ? errors[error] : null;

  return (
    <main id="main-content" className="category-page">
      <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>Reset password</span></div>
      <p className="eyebrow">ACCOUNT SECURITY</p>
      <h1>Choose a new password.</h1>
      <p className="category-description">Use at least 12 characters. Your new password is sent securely to the authentication service and is never stored by this application.</p>
      <form className="auth-form" action="/api/auth/update-password" method="post">
        <label htmlFor="password">New password</label>
        <input id="password" name="password" type="password" autoComplete="new-password" minLength={12} maxLength={72} required />
        <label htmlFor="confirm_password">Confirm new password</label>
        <input id="confirm_password" name="confirm_password" type="password" autoComplete="new-password" minLength={12} maxLength={72} required />
        {message && <p className="form-error" role="alert">{message}</p>}
        <button className="button button-primary" type="submit">Update password</button>
      </form>
    </main>
  );
}
