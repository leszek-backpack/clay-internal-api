# Plugin release status

As of 2026-10-01, Rex has a working local developer-preview plugin. Public
ChatGPT directory submission and approval are **not complete**.

## Verified locally

The MCP adapter exposes 19 tools for operating Clay, including creating tables,
adding/configuring columns, adding/editing records, explicit execution, result
inspection, schema reuse and cost inspection. The preview uses Rex's existing
internal Clay API client with an account session configured locally.

The plugin was installed through the personal marketplace. A real stdio MCP
canary created an isolated Clay table with three fictional companies, added
employee counts of 10, 50 and 200, and ran a qualification formula first on one
row, then on two more. Readback returned Not a fit, Qualified and Qualified.
No paid enrichment was used. This proves the tested create/configure/run/read
path; it does not prove every enrichment provider or a ChatGPT conversation.

The canary found that the SDK's workbook-level auto-run setting was ignored by
Clay. The adapter now explicitly disables the live table-level AUTO_RUN_ON flag
and verifies it before edits. The new-table path also removes the template's
single empty seed record after verifying that it contains no input values.

## Public release dependencies

1. **Publisher identity.** The OpenAI dashboard refused plugin creation/upload
   pending individual or business identity verification. The account owner must
   complete this in Organization settings → General → Verifications. There is
   no uploaded submission or review identifier yet.
2. **Supported Clay integration.** OpenAI's published guidelines exclude plugins
   primarily serving as unofficial third-party connectors. The current session
   adapter is unofficial. Establish an authorized Clay integration and a
   supported authentication/API route covering actual table construction and
   operation before representing the plugin as eligible. Merely wrapping the
   existing session adapter in our own OAuth would not establish this.
3. **Production service.** Implement and deploy stable HTTPS MCP with per-user
   authentication and account isolation using that supported integration. No
   public production server or multi-user authentication has been deployed.
   The loopback HTTP option is development-only and must not be exposed publicly.
4. **Onboarding and review.** Complete end-user connection/reconnection flows,
   privacy/support materials, test the real ChatGPT conversational path and UI,
   prepare reviewer access, upload the production package and submit for review.
   Publication remains subject to OpenAI's review.

These are outstanding release requirements, not completed implementation claims.
The owner's request remains public availability of Rex as a plugin that operates
Clay; a local preview or a cost-report-only tool does not finish that request.

## Primary references

- [OpenAI submission process](https://developers.openai.com/plugins/deploy/submission)
- [OpenAI plugin guidelines](https://developers.openai.com/plugins/plugin-guidelines)
- [OpenAI MCP server guide](https://developers.openai.com/plugins/build/mcp-server)
- [OpenAI authentication guide](https://developers.openai.com/plugins/build/auth)
- [Clay partner program](https://www.clay.com/blog/announcing-the-clay-partner-program)
