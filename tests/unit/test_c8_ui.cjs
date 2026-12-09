const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const src = fs.readFileSync("droneguard/ui/app.js", "utf8");

function section(start, end) {
    const a = src.indexOf(start);
    const b = src.indexOf(end, a + start.length);
    assert.ok(a >= 0 && b > a, start);
    return src.slice(a, b);
}

const code =
    section("const $ =", "let S =") +
    section("function alertCategory(", "function renderAlerts(") +
    section("function receiptCell(", "function renderEvidence(") +
    section("function c9cell(", "function renderReport(");

const ctx = vm.createContext({});
vm.runInContext(code, ctx);

const tests = [
    ["Timely receipt", () => {
        assert.match(ctx.receiptCell({
            receipt: {
                anchoring_status: "on_time",
                server_received_utc_ms: 1796756400000
            }
        }, "IN_FLIGHT"), /on_time/);
    }],
    ["Late receipt", () => {
        assert.match(ctx.receiptCell({
            receipt: {
                anchoring_status: "late",
                server_received_utc_ms: 1796756400000
            }
        }, "IN_FLIGHT"), /does not establish capture time/);
    }],
    ["Reconnected receipt", () => {
        assert.match(ctx.receiptCell({
            receipt: {anchoring_status: "after_reconnect"}
        }, "IN_FLIGHT"), /assess timing separately/);
    }],
    ["Pending receipt", () => {
        assert.match(ctx.receiptCell({}, "IN_FLIGHT"),
            /Receipt pending/);
    }],
    ["Missing receipt", () => {
        assert.match(ctx.receiptCell({}, "COMPLETED"),
            /Receipt missing/);
    }],
    ["Availability classification", () => {
        assert.equal(ctx.alertCategory({
            alert: "MISSING_RECEIPT"
        }), "Evidence availability");
    }],
    ["Integrity classification", () => {
        assert.equal(ctx.alertCategory({
            alert: "INVALID_RECEIPT"
        }), "Evidence integrity");
    }],
    ["Timing classification", () => {
        assert.equal(ctx.alertCategory({
            alert: "TIMESTAMP_INCONSISTENCY"
        }), "Timing consistency");
    }],
    ["Unknown decision", () => {
        assert.match(ctx.ruleCell(null), /Not reported/);
    }],
    ["Failed baseline", () => {
        assert.match(ctx.singleLogCell({
            c9: {single_log_check: {
                status: "failed",
                execution_status: "failed"
            }}
        }, "altitude"), /Execution failed/);
    }]
];

for (const [name, test] of tests) {
    test();
    console.log("PASS:", name);
}

console.log(`${tests.length}/${tests.length} UI tests passed`);
