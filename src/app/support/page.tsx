import type { Metadata } from "next";
import { LegalPage } from "@/components/legal-page";

export const metadata: Metadata = {
  title: "Help and Support",
  description: "Find troubleshooting steps and report a problem with Awrlod's video link checker or download service.",
  alternates: { canonical: "/support" },
};

export default function SupportPage() {
  return <LegalPage eyebrow="RESOURCES / SUPPORT" title="How can we help?" intro="If something is not working as expected, send a clear report through the project’s public issue tracker.">
    <h2>Report a problem</h2><p>Use GitHub Issues to report a bug, describe the steps that led to it, and include the browser and device you were using. Never include passwords, private links, access tokens, or other sensitive information.</p>
    <p><a className="legal-action" href="https://github.com/Audaa-Cyber/Awrlod/issues" target="_blank" rel="noreferrer">Open Awrlod support issues ↗</a></p>
    <h2>Before you report</h2><ul><li>Check that the link is complete and publicly accessible.</li><li>Confirm that the selected platform matches the link.</li><li>Remember that recognizing a platform does not mean downloads are enabled for it.</li><li>Include the approximate time and exact error message, but remove personal or sensitive information.</li></ul>
    <h2>Privacy and legal requests</h2><p>For privacy or terms questions, use the issue tracker carefully and avoid posting personal data publicly. We will add a private contact channel if one becomes available.</p>
  </LegalPage>;
}
