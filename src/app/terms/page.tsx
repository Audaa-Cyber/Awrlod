import type { Metadata } from "next";
import { LegalPage } from "@/components/legal-page";

export const metadata: Metadata = {
  title: "Terms of Service",
  description: "Read Awrlod's terms for permitted video downloads, content ownership, platform rules, fair-use limits, and prohibited activity.",
  alternates: { canonical: "/terms" },
  robots: { index: true, follow: true },
};

export default function TermsPage() {
  return (
    <LegalPage eyebrow="LEGAL / TERMS" title="Terms of Service" intro="By accessing or using Awrlod, you agree to these terms. If you do not agree, do not use the Service.">
      <h2>1. What Awrlod provides</h2>
      <p>Awrlod is a tool for checking supported video links and, where an integration is enabled and the request is permitted, retrieving media information and processing a download. Platform recognition does not mean that downloading is available. Features and supported integrations may change or be unavailable.</p>
      <h2>2. You must have permission</h2>
      <p>You may submit or download content only when you own it or have all permissions, licenses, and legal rights required to do so. A publicly accessible link does not automatically grant permission to download, copy, distribute, modify, or reuse the content.</p>
      <h2>3. Follow platform rules and applicable law</h2>
      <p>You are responsible for complying with applicable laws, copyright and intellectual-property rights, privacy and publicity rights, and the terms and policies of the platform where content is hosted. Do not use Awrlod in a way that violates a platform’s rules or a creator’s rights.</p>
      <h2>4. Prohibited uses</h2>
      <ul>
        <li>Downloading, copying, distributing, or reusing content without the necessary rights or permission.</li>
        <li>Bypassing DRM, paywalls, authentication, access controls, or technical restrictions.</li>
        <li>Using the Service to harass, stalk, threaten, defame, or infringe the rights of another person.</li>
        <li>Submitting malicious links, attempting SSRF or other attacks, probing infrastructure, or disrupting the Service.</li>
        <li>Automating requests in a way that evades rate limits, quotas, or other safeguards.</li>
        <li>Using the Service for unlawful, fraudulent, or otherwise abusive activity.</li>
      </ul>
      <h2>5. Fair use limits</h2>
      <p>Awrlod may apply daily search and download limits, request throttling, file-size limits, concurrency limits, and other safeguards. Limits may change to protect availability and prevent abuse. Attempts to evade them may result in blocked requests.</p>
      <h2>6. Third-party services</h2>
      <p>Awrlod may interact with third-party platforms or providers when a permitted integration is enabled. Those services are independent of Awrlod. We do not own or control third-party content, platforms, availability, or policies. Your use of those services remains subject to their terms.</p>
      <h2>7. Your responsibility</h2>
      <p>You are responsible for the links you submit, the content you choose to download, and what you do with downloaded files. You agree not to misuse the Service or cause harm to Awrlod, other users, content owners, or third parties.</p>
      <h2>8. Availability and changes</h2>
      <p>The Service is provided on an “as available” basis. We may modify, suspend, restrict, or discontinue any feature or integration at any time. We do not guarantee uninterrupted access, successful processing, a particular resolution, or permanent availability of any file.</p>
      <h2>9. Disclaimer and limitation</h2>
      <p>To the maximum extent permitted by applicable law, Awrlod is provided without warranties of any kind, whether express or implied. To the maximum extent permitted by law, the people operating the Service will not be liable for indirect, incidental, special, consequential, or punitive damages, or for loss of data, profits, rights, or access arising from use of the Service. Nothing in these terms excludes liability that cannot legally be excluded.</p>
      <h2>10. Suspension</h2>
      <p>We may block or limit access when we reasonably believe the Service is being abused, used unlawfully, or used in a way that creates security, legal, or operational risk.</p>
      <h2>11. Changes to these terms</h2>
      <p>We may revise these terms as the Service evolves. The “Last updated” date at the top identifies the latest revision. Continued use after an update means the revised terms apply to subsequent use, to the extent permitted by law.</p>
      <h2>12. Contact</h2>
      <p>Questions about these terms can be raised through the <a href="https://github.com/Audaa-Cyber/Awrlod/issues" target="_blank" rel="noreferrer">Awrlod GitHub issue tracker</a>. Do not publish confidential or personal information in a public issue.</p>
      <p className="legal-note">These terms are a starting point for the product, not a substitute for jurisdiction-specific legal review. Add the operator’s legal identity, governing law, and any required consumer disclosures before launch.</p>
    </LegalPage>
  );
}
