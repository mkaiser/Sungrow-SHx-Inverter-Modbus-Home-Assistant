// The agent guard for OpenCode and Kilo, which run no shell pre-tool hook but load plugins.
// guard.py --write writes .opencode/plugins/agent-guard.ts and .kilo/plugins/agent-guard.ts, each
// one top-level re-export of this file: a formatter (Prettier, any indent width) leaves those
// alone, so guard.py --check can compare them byte for byte. Every tool call goes through
// guard.py; a block, a missing guard.py or a missing python3 refuses the call.
// Plain JavaScript, no imports beyond node: (both agents run it in their own runtime).
// Upstream-owned.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL("../..", import.meta.url));
const GUARD = fileURLToPath(new URL("guard.py", import.meta.url));

/** guard.py's reason to block the call (payload: the JSON it reads), or undefined */
function guard(payload) {
    if (!existsSync(GUARD)) return `agent guard missing: ${GUARD}`;
    const r = spawnSync("python3", [GUARD], {
        cwd: ROOT,
        encoding: "utf8",
        timeout: 60000,
        input: JSON.stringify(payload),
    });
    if (r.status === 0) return undefined;
    return (r.stderr || "").trim() || `agent guard failed: ${r.error?.message ?? "exit " + r.status}`;
}

/** OpenCode 2 (its default export, the shape of Plugin.define): every permission check, of any
 * agent, of subagents and of the tools a Code Mode program (`execute`) calls, passes the `evaluate`
 * hook; an MCP tool's check names the tool and carries its arguments as `metadata.input` */
export const opencodeGuard = {
    id: "copier-agent-workflow-guard",
    setup: async (ctx) => {
        await ctx.permission.hook("evaluate", (ev) => {
            if (ev.effect === "deny") return;
            const why = guard({ opencode: { action: ev.action, resources: ev.resources, metadata: ev.metadata } });
            if (why === undefined) return;
            ev.effect = "deny";
            ev.message = why;
        });
    },
};

/** the MCP server whose tool `tool` is, as Kilo names its tools (`<server>_<tool>`, each part with
 * `[^a-zA-Z0-9_-]` as `_`), asked from Kilo's running server list; undefined for any other tool */
async function kiloMcpServer(client, tool) {
    const res = await client.mcp.status();
    const names = Object.keys(res?.data ?? {}).map((n) => n.replace(/[^a-zA-Z0-9_-]/gu, "_"));
    return names.sort((a, b) => b.length - a.length).find((n) => tool.startsWith(n + "_"));
}

/** Kilo (OpenCode 1 plugin API): a throw in tool.execute.before refuses the call; every tool call
 * passes it, a subagent's and an MCP tool's (direct or from a Code Mode program) too */
export const AgentGuard = async ({ client }) => ({
    "tool.execute.before": async (input, output) => {
        let server;
        try {
            server = await kiloMcpServer(client, input.tool);
        } catch (e) {
            throw new Error(`agent guard: Kilo's MCP server list failed: ${e?.message ?? e}`);
        }
        const why = guard({ kilo: { tool: input.tool, args: output.args, mcp: server !== undefined } });
        if (why !== undefined) throw new Error(why);
    },
});
