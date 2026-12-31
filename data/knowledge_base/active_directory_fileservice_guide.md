# OpsPilot Corp — Active Directory & File Share Access Guide

## File Share Access Requests
- Requests for read/write access to shared network folders (`\\fileserver\...`) must specify the exact folder path, access level (Read-Only vs. Read/Write), and business justification.
- Manager or **Data Owner approval** is required before the IAM or Fileservice team adds the user to the corresponding Active Directory security group.
- Standard fulfillment SLA: P3 (24 business hours).

## Account Lockouts & Password Resets
- Verify the employee's identity using two verification factors before unlocking an AD account or issuing a temporary password reset.
- Never send plaintext passwords via email; use the self-service portal or approved MFA reset flow.
