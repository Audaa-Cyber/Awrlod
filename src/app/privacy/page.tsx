import type { Metadata } from "next";
import { LegalPage } from "@/components/legal-page";

export const metadata: Metadata = {
  title: "Privacy Policy",
  description: "Read how Awrlod handles submitted video links, temporary download jobs, session cookies, quota data, and retention.",
  alternates: { canonical: "/privacy" },
  robots: { index: true, follow: true },
};

export default function PrivacyPolicyPage() {
  return (
    <LegalPage eyebrow="LEGAL / PRIVACY" title="Privacy Policy" intro="Awrlod is designed to work without accounts or a personal download history. This policy explains the limited information the service processes to operate, protect, and improve the product.">
      <h2>1. Scope</h2>
      <p>This policy applies to the Awrlod website and its related API services (the “Service”). It describes the current intended behavior of the application. Hosting providers, infrastructure providers, and third-party video platforms may separately process information under their own policies.</p>
      <h2>2. Information we process</h2>
      <ul>
        <li><strong>Video links you submit.</strong> A submitted link is sent to Awrlod’s server to validate the URL and, where an authorized platform integration is enabled, request video metadata and available formats. For a download job, the source URL is encrypted in the job store while the job record is retained, including after completion until its expiry and cleanup.</li>
        <li><strong>Temporary session token.</strong> The site may set a random, HTTP-only, same-site cookie named <code>awrlod_client</code>. It helps associate quota usage and download jobs with the same browser session. It is not an account or a cross-site advertising identifier.</li>
        <li><strong>Network information.</strong> The service processes the connecting IP address to enforce abuse controls and daily limits. Quota databases store keyed, HMAC-derived identifiers rather than raw IP addresses or browser tokens.</li>
        <li><strong>Operational aggregates.</strong> Awrlod records daily totals such as page views, successful and failed searches, successful and failed downloads, platform usage, and processing time. The aggregate metrics database is designed not to store individual event rows, submitted URLs, IP addresses, browser tokens, job IDs, or provider video IDs.</li>
        <li><strong>Technical request data.</strong> The website host, API host, and infrastructure providers may process standard connection and diagnostic information needed to deliver and secure the Service. Their own retention and logging practices may apply.</li>
      </ul>
      <h2>3. Why we process it</h2>
      <p>We use this information to validate links, retrieve permitted metadata, create and deliver requested files, enforce fair-use limits, prevent abuse, troubleshoot failures, and understand aggregate product performance. We do not sell personal information or use the session token for advertising profiles.</p>
      <h2>4. Cookies and browser storage</h2>
      <p>The <code>awrlod_client</code> cookie is a first-party, HTTP-only session cookie with the SameSite attribute set to Strict. In production it is configured as Secure. It supports quota enforcement and job ownership. Awrlod does not require an account and does not use this cookie as a marketing tracker.</p>
      <h2>5. Retention and deletion</h2>
      <ul>
        <li>Temporary media files are intended to be removed after delivery or when the associated job expires. Failed or abandoned jobs are subject to expiry and cleanup.</li>
        <li>Encrypted source references and job state are retained for the job’s operational lifetime and until its configured expiry/cleanup period. A completed job record may remain briefly after its file has been delivered.</li>
        <li>Quota identifiers and daily quota counters are automatically purged after the short retention window used for quota enforcement (currently seven days).</li>
        <li>Anonymous daily aggregate metrics are retained for up to 90 days.</li>
        <li>Session cookies remain in the browser until the browser session ends or the user clears them.</li>
      </ul>
      <p>Actual deletion timing can be affected by backups, infrastructure logs, or service-provider retention policies. Awrlod does not maintain a user-facing account or download-history page.</p>
      <h2>6. Third-party platforms</h2>
      <p>When an integration is enabled and a request is permitted, the submitted link may be sent to the relevant platform or integration provider to retrieve metadata or media. Those services operate independently and may process requests under their own terms and privacy policies. Awrlod does not control their practices.</p>
      <h2>7. Security</h2>
      <p>Awrlod uses measures such as encrypted job source references, keyed quota identifiers, request validation, temporary download tokens, access controls, and automatic cleanup. No internet service can guarantee absolute security, and deployment configuration and infrastructure also affect protection.</p>
      <h2>8. Children</h2>
      <p>The Service is not directed to children and should not be used by anyone who is not legally permitted to use it under applicable law.</p>
      <h2>9. Changes to this policy</h2>
      <p>We may update this policy as the Service changes. The “Last updated” date at the top indicates the latest revision. Continued use after an update means the revised policy applies to subsequent use, to the extent permitted by law.</p>
      <h2>10. Contact</h2>
      <p>For privacy questions or requests, contact the project through the <a href="https://github.com/Audaa-Cyber/Awrlod/issues" target="_blank" rel="noreferrer">Awrlod GitHub issue tracker</a>. Do not post private or sensitive information in a public issue.</p>
      <p className="legal-note">This policy is a product disclosure, not legal advice. Before public launch, have it reviewed for the laws and jurisdictions that apply to the operator and users.</p>
    </LegalPage>
  );
}
