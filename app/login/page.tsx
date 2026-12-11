import Link from "next/link";

const messages: Record<string, string> = {
  "recovery-sent": "If that email address belongs to an account, a password reset link has been sent.",
  "password-updated": "Your password has been updated. Sign in with your new password."
};

const errors: Record<string, string> = {
  unavailable: "Sign-in is temporarily unavailable. Please try again later.",
  invalid: "Enter a valid email address and password.",
  credentials: "The email or password could not be verified.",
  confirmation: "Your account may require email confirmation before sign-in.",
  session: "Your session expired or could not be refreshed. Please sign in again.",
  recovery: "This password recovery link is invalid or expired. Request a new one."
};

export default async function LoginPage({
  searchParams
}: {
  searchParams: Promise<{ error?: string; message?: string }>;
}) {
  const { error, message: messageKey } = await searchParams;
  const errorMessage = error ? errors[error] : null;
  const notice = messageKey ? messages[messageKey] : null;

  return (
    <main id="main-content" className="category-page">
      <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><span>Sign in</span></div>
      <p className="eyebrow">ACCOUNT ACCESS</p>
      <h1>Sign in securely.</h1>
      <p className="category-description">Your session is held in secure, HTTP-only cookies. Your access token is never placed in browser storage or displayed in the page.</p>
      <form className="auth-form" action="/api/auth/login" method="post">
        <label htmlFor="email">Email address</label>
        <input id="email" name="email" type="email" autoComplete="username" maxLength={254} required />
        <label htmlFor="password">Password</label>
        <input id="password" name="password" type="password" autoComplete="current-password" maxLength={1024} required />
        {errorMessage && <p className="form-error" role="alert">{errorMessage}</p>}
        {notice && <p className="form-help" role="status">{notice}</p>}
        <button className="button button-primary" type="submit">Sign in</button>
      </form>
      <p className="form-help"><Link href="/forgot-password">Forgot your password?</Link></p>
      <p className="form-help">Account registration is not enabled in this preview. No submission is accepted until authentication and the hosted database have been validated.</p>
    </main>
  );
}
