import Link from "next/link";

const errors: Record<string, string> = {
  invalid: "Enter a valid email address.",
  unavailable: "Password recovery is temporarily unavailable. Please try again later."
};

export default async function ForgotPasswordPage({
  searchParams
}: {
  searchParams: Promise<{ error?: string }>;
}) {
  const { error } = await searchParams;
  const message = error ? errors[error] : null;

  return (
    <main id="main-content" className="category-page">
      <div className="breadcrumb"><Link href="/">Directory</Link><span aria-hidden="true">/</span><Link href="/login">Sign in</Link><span aria-hidden="true">/</span><span>Recover account</span></div>
      <p className="eyebrow">ACCOUNT RECOVERY</p>
      <h1>Reset your password.</h1>
      <p className="category-description">Enter the email address associated with your account. If an account exists, Supabase will send a password reset link.</p>
      <form className="auth-form" action="/api/auth/recover" method="post">
        <label htmlFor="email">Email address</label>
        <input id="email" name="email" type="email" autoComplete="email" maxLength={254} required />
        {message && <p className="form-error" role="alert">{message}</p>}
        <button className="button button-primary" type="submit">Send reset link</button>
      </form>
    </main>
  );
}
