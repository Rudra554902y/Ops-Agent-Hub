======================================================================
AETHERA TECHNOLOGIES INTERNAL WIKI / TROUBLESHOOTING GUIDE
Document Code: AE-APP-D54991
Title: Internal ERP Connection Failures Troubleshooting
Category: Applications
Date of Release: 2025-01-10 | Last Modified: 2026-08-01
Classification: INTERNAL ONLY
======================================================================

1. OVERVIEW & PROBLEM DESCRIPTION
This Troubleshooting Guide provides instructions for diagnosing and resolving issues relating to "Internal ERP Connection Failures Troubleshooting" within the Aethera Technologies corporate infrastructure.
Users frequently encounter connection timeout errors, validation loop indicators, or protocol synchronization conflicts when attempting to interact with this system.
The system depends heavily on Active Directory synchronization (AD domain: AETHERA.INTERNAL) and network firewall policies (Zone: Trust-Internal-Secure).
Any modifications or overrides must be logged under the Global IT Change Board policies.

2. COMPREHENSIVE SYMPTOMS AND EVIDENCE
Support tickets escalated to tier 2 diagnostics report the following indicators:
*   Error code 0x800C000B (SSL Session Negotiation Timeout) is logged in the user's workspace client tracing console.
*   The application event viewer shows Event ID 4096: "AD Domain Service did not respond within the configured timeout window of 5000ms."
*   Connection attempts to the endpoint result in HTTP status 504 (Gateway Timeout) or 403 (Forbidden) after a 30-second delay.
*   System memory usage spikes to 95% on local client adapters due to retry loops and unhandled connection polling threads.
*   Users see an endless load spinner on the https://sso.aethera.net login page when using Safari or Chromium-based browsers on macOS.

3. ROOT CAUSE ANALYSIS & IMPLICATIONS
Investigation has identified two primary root causes for failures in this subsystem:
A. DNS Resolution Latency: The primary internal DNS server (IP: 10.150.10.4) experiences query queue spikes during peak shift change hours (08:30 - 09:30 AM EST).
This results in host resolution delays for vpn.aethera.com and ae-prod-db-01.aethera.internal, causing clients to timeout before completing the TLS handshake.
B. Kerberos Keytab Expiry: Service Accounts registered under the AETHERA.INTERNAL domain controller require automatic keytab rotation every 180 days.
If keytabs fail to refresh due to network sync issues on domain controller `ae-ad-dc-01`, authentication tokens are rejected, forcing users into validation loop errors.

4. RESOLUTION & DIAGNOSTIC WALKTHROUGH
Operators must execute the following procedures in order to safely restore service:

Step 4.1: Perform Local Cache Flushing
Execute the following diagnostic commands from an elevated command prompt (Windows PowerShell run as Administrator):
```powershell
# Flush DNS resolver cache
ipconfig /flushdns

# Re-register DNS names
ipconfig /registerdns

# Clear Active Directory local credentials cache
klist purge
```
On Linux/macOS terminals, execute:
```bash
# Clear local resolver cache
sudo killall -HUP mDNSResponder

# Confirm resolution resolves to correct IP
nslookup vpn.aethera.com 10.150.10.4
```

Step 4.2: Verify Server Firewall Group Access
Check port connectivity to the authentication controller using test-netconnection:
```powershell
Test-NetConnection -ComputerName ae-prod-db-01.aethera.internal -Port 5432
```
If the output shows TcpTestSucceeded: False, immediately open a ticket with the Network Security Group to allow ingress from the User Zone to the Database Zone.

Step 4.3: Restart Local Client Services
For Windows users, locate the "Aethera Core Agent" service in services.msc and click Restart. 
For Linux clients running Docker or Kubernetes nodes:
```bash
kubectl rollout restart deployment/aethera-client-agent -n ae-production
```

5. VERIFICATION & POST-RESOLUTION CHECKLIST
After completing the resolution steps, verify operational status:
[ ] Ping target database host `ae-prod-db-01.aethera.internal` and ensure latency is <15ms.
[ ] Open https://sso.aethera.net in private browsing mode and attempt authorization using your Aethera domain credentials.
[ ] Confirm that no further Event ID 4096 log messages are appended to the application events list.
[ ] Run the verification script: `C:\Aethera\Tools\verify-auth-conn.ps1 -TestType Full`.

6. RELATED SYSTEMS & DOCUMENTATION
*   SOP-AUTH-09: Multi-Factor Authentication (MFA) Setup Guide
*   RUN-VPN-03: Global Secure Connect Configuration Details
*   KB-NET-12: DNS and Internal Host Resolution Maps
*   Database Cluster Maintenance Log: `https://wiki.aethera.net/ops/databases`
KEYWORDS: Aethera, VPN, SSO, DNS, Authentication, Active Directory, Timeout, Kerberos, Port 5432, TLS Handshake, SOP, Runbook, Troubleshooting

In addition to the primary steps outlined, it is highly recommended to monitor network topology and check the physical interface configurations for packet drops.
Aethera Technologies utilizes redundant network routing tables which are updated dynamically via OSPF protocols across our dual-homed corporate offices.
If problems persist, contact the global IT Service Desk and escalate to the Tier 3 Engineering Infrastructure queue under Incident Category Level 2.
Ensure that local client operating system updates are fully updated to prevent software library conflicts with the core client agents.
Security audit trails are maintained for all authentication attempts to satisfy external compliance requirements and internal security baselines.
For remote employees, confirm that your local home router DNS settings are not overriding Aethera's virtual network configurations.
In addition to the primary steps outlined, it is highly recommended to monitor network topology and check the physical interface configurations for packet drops.
Aethera Technologies utilizes redundant network routing tables which are updated dynamically via OSPF protocols across our dual-homed corporate offices.
If problems persist, contact the global IT Service Desk and escalate to the Tier 3 Engineering Infrastructure queue under Incident Category Level 2.
Ensure that local client operating system updates are fully updated to prevent software library conflicts with the core client agents.
Security audit trails are maintained for all authentication attempts to satisfy external compliance requirements and internal security baselines.
For remote employees, confirm that your local home router DNS settings are not overriding Aethera's virtual network configurations.
In addition to the primary steps outlined, it is highly recommended to monitor network topology and check the physical interface configurations for packet drops.
Aethera Technologies utilizes redundant network routing tables which are updated dynamically via OSPF protocols across our dual-homed corporate offices.
If problems persist, contact the global IT Service Desk and escalate to the Tier 3 Engineering Infrastructure queue under Incident Category Level 2.
Ensure that local client operating system updates are fully updated to prevent software library conflicts with the core client agents.
Security audit trails are maintained for all authentication attempts to satisfy external compliance requirements and internal security baselines.
For remote employees, confirm that your local home router DNS settings are not overriding Aethera's virtual network configurations.
In addition to the primary steps outlined, it is highly recommended to monitor network topology and check the physical interface configurations for packet drops.
Aethera Technologies utilizes redundant network routing tables which are updated dynamically via OSPF protocols across our dual-homed corporate offices.
If problems persist, contact the global IT Service Desk and escalate to the Tier 3 Engineering Infrastructure queue under Incident Category Level 2.
Ensure that local client operating system updates are fully updated to prevent software library conflicts with the core client agents.
Security audit trails are maintained for all authentication attempts to satisfy external compliance requirements and internal security baselines.
For remote employees, confirm that your local home router DNS settings are not overriding Aethera's virtual network configurations.