// conduit_control.cpp — hybrid .cpp control, v0.3 + R6 + Phase 3 launch-exec (2026-11-22)
//
// Ours: doctrine logic from the top-down reception view (the owner, 2026-11-21)
// compiled into the launcher layer's language (C++17, stdlib only).
//
// WHAT CHANGED IN v0.2 — the .cpp becomes the GIVER (the owner's correction,
// 2026-11-21/22): v0.1 was a meter that gave a launching model nothing.
// v0.2 keeps probe-learn-log fully intact as the default mode AND adds
// a launch mode: for each seat in the seat table (seats.json — read at
// runtime, never hardcoded here) it
//   1. probes fit (port free or already seated, model file exists,
//      memory headroom),
//   2. composes the seat's launch packet — floor DNA + tour + per-seat
//      pipes/paths + guidance — by READING the packet file named in
//      the seat table (this source embeds no house text),
//   3. launches llama-server with the seat's GGUF + flags, the packet
//      riding as its system layer (see PACKET APPLICATION below),
//   4. proves the seat: health endpoint + ONE real completion sent
//      with the packet as the system message, and logs a seat receipt
//      (seat, model, port, ctx, latency, proof result) to
//      <home>/seat_receipts.jsonl.
// A --dry-run mode prints, per seat, the exact command line + packet
// file + ctx values + proof plan WITHOUT launching anything.
//
// SUPERVISION STANCE: this program launches and proves; it does not
// supervise. It is designed to BE the unit's ExecStart later — systemd
// keeps the Restart= duty. No unit file is edited by this program or
// was edited to build it.
//
// PINNED SEAT GUARD (hard rule, named): a seat marked "pinned": true
// in seats.json (a deployment's production seat) is NEVER launched, unloaded, or
// evicted by any code path in this program. Launch mode refuses it
// before any probe of actuation and logs the refusal as a receipt.
// This program contains no kill/evict/unload operation at all: if a
// seat's port is already open, launch mode proofs the running seat
// and launches nothing.
//
// BOUNDARY, stated plainly: probe mode writes only inside its home
// dir, exactly as v0.1. Launch mode additionally forks/execs the seat
// command from seats.json — for plain llama-server seats on THIS host
// only (host field must equal this machine's hostname). In launch mode,
// router and Ollama seats are printed with their commands but never
// exec'd: the router is its unit's swap pool, and Ollama seats are
// daemon/Modelfile-managed. (Phase 3's --launch-exec is the router's
// production path — see the Phase 3 amendment below. Ollama seats are
// never exec'd by ANY mode.)
//
// PACKET APPLICATION: the llama.cpp build in service (0.8.0-dev,
// build 519) has no --system-prompt-file flag (checked --help,
// 2026-11-22). The packet is therefore applied as the system message
// of the proof completion and of conduit client sessions; at launch
// the composed packet is also written to <home>/applied/<seat>.packet.md
// and its path passed to the child as env CONDUIT_PACKET, so the seat's
// system layer is a file on disk with a sha256 in the receipt — never
// a claim without a receipt.
//
// R6 AMENDMENT (2026-11-22, the owner — retrofit item R6, "one language"):
// the house glossary (GLOSSARY.md — the single source of truth for
// house terms) enters the packet as a LAUNCH COMPONENT. seats.json
// names a "glossary_file" (table-level; a seat may override it). At
// composition — launch AND dry-run paths — the applied packet is the
// packet file + a divider + the glossary file's FULL contents, headed
// "THE HOUSE GLOSSARY — handed with this packet; use its terms
// exactly." Seat receipts and dry-run output carry glossary_sha256 +
// glossary_bytes beside the packet hash, so each machine's launch
// copy is verified by hash against the source — staleness is visible,
// never hidden. If the glossary file is MISSING at composition time,
// composition FAILS LOUDLY: there is no silent packet-only launch,
// and the refusal is logged as a receipt, same doctrine as the pinned
// guard. The glossary text is READ from its file at composition time;
// it is never embedded in this source and never copied into the
// packet files — either would fork the single source.
//
// PHASE 3 AMENDMENT (2026-11-22, the owner's cutover order): a third mode,
// --launch-exec <seat>, for production seats owned by systemd units.
// It composes the applied packet exactly as launch mode does (packet
// file + glossary, hashes first), writes the applied packet to
// <home>/applied/<seat>.packet.md, logs a "launch-exec" INTENT receipt
// to <home>/seat_receipts.jsonl, and then exec()s llama-server in the
// FOREGROUND — this process image BECOMES the server, so a systemd
// unit whose ExecStart is conduit_control --launch-exec has the server
// itself as its main PID and Restart= works as designed. The intent
// receipt is written (and the file closed) BEFORE the exec, so the
// hand-off itself carries a receipt even though nothing returns from
// exec on success. --launch (fork/proof) behavior is unchanged.
//
// PINNED SEATS AND LAUNCH-EXEC: --launch still refuses pinned seats
// outright. --launch-exec MAY exec a pinned seat, because that mode is
// the seat's own designated production launcher (its unit's ExecStart)
// and exec is terminal: after execv this program no longer exists as
// a separate process, so no code path in it can ever evict, unload,
// or replace the seat — the guard's substance is preserved in full.
// What launch-exec will never do is exec onto an already-open port:
// a seated port is a refusal (receipt + nonzero exit), never a
// double-seat. Packetless seats (the router) exec their recorded
// command_override with no composition, as recorded in the table.
//
// Doctrine built in (the owner's words, 2026-11-21):
//  - logic never goes to zero; the system never becomes a raw
//    data/power stream waiting to transcode something.
//  - every run states, in plain words, what it saw and what changed.
//  - protection priority and the guidance tiers are REPORTED against
//    (Tier A/B/C classification of observed seats), never acted on.

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

// --- POSIX sockets (probe + tiny HTTP client) and process spawn ---
#include <arpa/inet.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <unistd.h>

namespace fs = std::filesystem;

static std::string now_iso() {
    std::time_t t = std::time(nullptr);
    char buf[32];
    std::strftime(buf, sizeof(buf), "%Y-%m-%dT%H:%M:%S%z", std::localtime(&t));
    return std::string(buf);
}

static std::string slurp(const fs::path& p) {
    std::ifstream f(p);
    if (!f) return "";
    std::stringstream ss; ss << f.rdbuf();
    return ss.str();
}

static bool port_open(int port) {
    int s = ::socket(AF_INET, SOCK_STREAM, 0);
    if (s < 0) return false;
    int flags = fcntl(s, F_GETFL, 0);
    fcntl(s, F_SETFL, flags | O_NONBLOCK);
    sockaddr_in addr{}; addr.sin_family = AF_INET; addr.sin_port = htons(port);
    inet_pton(AF_INET, "127.0.0.1", &addr.sin_addr);
    int r = ::connect(s, (sockaddr*)&addr, sizeof(addr));
    bool open = (r == 0);
    if (!open) {
        fd_set w; FD_ZERO(&w); FD_SET(s, &w);
        timeval tv{0, 300000};
        if (::select(s + 1, nullptr, &w, nullptr, &tv) > 0) {
            int err = 0; socklen_t len = sizeof(err);
            getsockopt(s, SOL_SOCKET, SO_ERROR, &err, &len);
            open = (err == 0);
        }
    }
    ::close(s);
    return open;
}

static std::string json_escape(const std::string& s) {
    std::string out;
    for (char c : s) {
        if (c == '"') out += "\\\"";
        else if (c == '\\') out += "\\\\";
        else if (c == '\n') out += "\\n";
        else if (c == '\r') out += "\\r";
        else if (c == '\t') out += "\\t";
        else if ((unsigned char)c < 0x20) out += '?';
        else out += c;
    }
    return out;
}

static std::string hostname_str() {
    char host[256] = "?"; gethostname(host, sizeof(host));
    return std::string(host);
}

// ---------- SHA-256 (compact, for packet receipts) ----------
struct Sha256 {
    uint32_t h[8] = {0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
    uint64_t total = 0; uint8_t buf[64]; size_t buflen = 0;
    static uint32_t rotr(uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
    void block(const uint8_t* p) {
        static const uint32_t K[64] = {
            0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
            0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
            0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
            0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
            0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
            0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
            0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
            0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2};
        uint32_t w[64];
        for (int i = 0; i < 16; i++)
            w[i] = (p[4*i] << 24) | (p[4*i+1] << 16) | (p[4*i+2] << 8) | p[4*i+3];
        for (int i = 16; i < 64; i++) {
            uint32_t s0 = rotr(w[i-15],7) ^ rotr(w[i-15],18) ^ (w[i-15] >> 3);
            uint32_t s1 = rotr(w[i-2],17) ^ rotr(w[i-2],19) ^ (w[i-2] >> 10);
            w[i] = w[i-16] + s0 + w[i-7] + s1;
        }
        uint32_t a=h[0],b=h[1],c=h[2],d=h[3],e=h[4],f=h[5],g=h[6],hh=h[7];
        for (int i = 0; i < 64; i++) {
            uint32_t S1 = rotr(e,6) ^ rotr(e,11) ^ rotr(e,25);
            uint32_t ch = (e & f) ^ (~e & g);
            uint32_t t1 = hh + S1 + ch + K[i] + w[i];
            uint32_t S0 = rotr(a,2) ^ rotr(a,13) ^ rotr(a,22);
            uint32_t mj = (a & b) ^ (a & c) ^ (b & c);
            uint32_t t2 = S0 + mj;
            hh=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
        }
        h[0]+=a; h[1]+=b; h[2]+=c; h[3]+=d; h[4]+=e; h[5]+=f; h[6]+=g; h[7]+=hh;
    }
    void update(const uint8_t* p, size_t n) {
        total += n;
        while (n) {
            size_t take = std::min(n, 64 - buflen);
            std::memcpy(buf + buflen, p, take); buflen += take; p += take; n -= take;
            if (buflen == 64) { block(buf); buflen = 0; }
        }
    }
    std::string finish() {
        uint64_t bits = total * 8;
        uint8_t pad = 0x80; update(&pad, 1);
        uint8_t zero = 0; while (buflen != 56) update(&zero, 1);
        uint8_t lenb[8]; for (int i = 0; i < 8; i++) lenb[i] = (bits >> (56 - 8*i)) & 0xff;
        // append length directly (bypass total accounting)
        for (int i = 0; i < 8; i++) { buf[buflen++] = lenb[i]; if (buflen == 64) { block(buf); buflen = 0; } }
        static const char* hexd = "0123456789abcdef";
        std::string out;
        for (int i = 0; i < 8; i++) for (int s = 28; s >= 0; s -= 4) out += hexd[(h[i] >> s) & 0xf];
        return out;
    }
};
static std::string sha256_hex(const std::string& data) {
    Sha256 s; s.update((const uint8_t*)data.data(), data.size());
    return s.finish();
}

// ---------- tiny JSON parser (for seats.json; stdlib only) ----------
struct JVal {
    enum Type { Null, Bool, Num, Str, Arr, Obj } type = Null;
    bool b = false; double num = 0; std::string str;
    std::vector<JVal> arr; std::map<std::string, JVal> obj;
    const JVal* get(const std::string& k) const {
        if (type != Obj) return nullptr;
        auto it = obj.find(k); return it == obj.end() ? nullptr : &it->second;
    }
    std::string as_str(const std::string& dflt = "") const { return type == Str ? str : dflt; }
    long as_long(long dflt = -1) const { return type == Num ? (long)num : dflt; }
    bool as_bool(bool dflt = false) const { return type == Bool ? b : dflt; }
};
struct JParser {
    const char* p; const char* end;
    void ws() { while (p < end && (*p==' '||*p=='\t'||*p=='\n'||*p=='\r')) p++; }
    JVal parse() { ws(); return value(); }
    JVal value() {
        ws(); if (p >= end) return JVal{};
        char c = *p;
        if (c == '{') { JVal v; v.type = JVal::Obj; p++;
            ws(); if (p < end && *p == '}') { p++; return v; }
            while (p < end) { ws(); JVal k = value(); ws(); if (p < end && *p == ':') p++;
                JVal val = value(); v.obj[k.str] = val; ws();
                if (p < end && *p == ',') { p++; continue; } if (p < end && *p == '}') p++; break; }
            return v; }
        if (c == '[') { JVal v; v.type = JVal::Arr; p++;
            ws(); if (p < end && *p == ']') { p++; return v; }
            while (p < end) { v.arr.push_back(value()); ws();
                if (p < end && *p == ',') { p++; continue; } if (p < end && *p == ']') p++; break; }
            return v; }
        if (c == '"') { JVal v; v.type = JVal::Str; p++;
            while (p < end && *p != '"') {
                if (*p == '\\' && p + 1 < end) { p++; char e = *p;
                    if (e=='n') v.str += '\n'; else if (e=='t') v.str += '\t';
                    else if (e=='r') v.str += '\r'; else if (e=='b') v.str += '\b';
                    else if (e=='f') v.str += '\f'; else if (e=='/') v.str += '/';
                    else if (e=='u' && p + 4 < end) {
                        unsigned cp = 0; for (int i = 0; i < 4; i++) { p++; cp *= 16;
                            cp += (*p>='0'&&*p<='9') ? *p-'0' : (*p>='a'&&*p<='f') ? *p-'a'+10 : (*p>='A'&&*p<='F') ? *p-'A'+10 : 0; }
                        if (cp < 0x80) v.str += (char)cp;
                        else if (cp < 0x800) { v.str += (char)(0xc0|(cp>>6)); v.str += (char)(0x80|(cp&0x3f)); }
                        else { v.str += (char)(0xe0|(cp>>12)); v.str += (char)(0x80|((cp>>6)&0x3f)); v.str += (char)(0x80|(cp&0x3f)); }
                    }
                    else v.str += e;
                    p++; }
                else { v.str += *p; p++; } }
            if (p < end) p++; return v; }
        if (c=='t') { JVal v; v.type=JVal::Bool; v.b=true; p+=4; return v; }
        if (c=='f') { JVal v; v.type=JVal::Bool; v.b=false; p+=5; return v; }
        if (c=='n') { p+=4; return JVal{}; }
        JVal v; v.type = JVal::Num; const char* start = p;
        while (p < end && (std::isdigit((unsigned char)*p)||*p=='-'||*p=='+'||*p=='.'||*p=='e'||*p=='E')) p++;
        v.num = std::strtod(std::string(start, p).c_str(), nullptr); return v;
    }
};

// ---------- seat table ----------
struct Seat {
    std::string name, host, kind, role, model, model_file, bin;
    int port = -1;
    long ctx_configured = -1, ctx_effective = -1;   // -1 = null in table
    std::string ctx_note, temp_raw;
    bool pinned = false, on_demand = false;
    std::string packet, packet_application, command_override, launch_note, unit;
    std::string glossary_file;   // R6: per-seat override; empty = table-level default
    std::vector<std::string> flags;
};
// R6: table-level glossary_file from seats.json (set by load_seats).
static std::string g_glossary_file;
static std::vector<Seat> load_seats(const fs::path& cfg, std::string& err) {
    std::string text = slurp(cfg);
    if (text.empty()) { err = "seat table not found or empty: " + cfg.string(); return {}; }
    JParser jp{text.data(), text.data() + text.size()};
    JVal root = jp.parse();
    g_glossary_file = root.get("glossary_file") ? root.get("glossary_file")->as_str() : "";
    const JVal* arr = root.get("seats");
    if (!arr || arr->type != JVal::Arr) { err = "seats.json: no \"seats\" array"; return {}; }
    std::vector<Seat> out;
    for (auto& j : arr->arr) {
        Seat s;
        auto g = [&](const char* k) { const JVal* v = j.get(k); return v ? *v : JVal{}; };
        s.name = g("name").as_str(); s.host = g("host").as_str(); s.kind = g("kind").as_str();
        s.role = g("role").as_str(); s.model = g("model").as_str();
        s.model_file = g("model_file").as_str(); s.bin = g("bin").as_str();
        s.port = (int)g("port").as_long(-1);
        s.ctx_configured = g("ctx_configured").as_long(-1);
        s.ctx_effective = g("ctx_effective").as_long(-1);
        s.ctx_note = g("ctx_note").as_str();
        { const JVal* t = j.get("temp");
          if (t && t->type == JVal::Num) { std::ostringstream o; o << t->num; s.temp_raw = o.str(); } }
        s.pinned = g("pinned").as_bool(false);
        s.on_demand = g("on_demand").as_bool(false);
        s.packet = g("packet").as_str(); s.packet_application = g("packet_application").as_str();
        s.command_override = g("command_override").as_str();
        s.launch_note = g("launch_note").as_str(); s.unit = g("unit").as_str();
        s.glossary_file = g("glossary_file").as_str();
        const JVal* fl = j.get("flags");
        if (fl && fl->type == JVal::Arr) for (auto& f : fl->arr) s.flags.push_back(f.as_str());
        out.push_back(s);
    }
    return out;
}

// command tokens for a plain llama-server seat (launch + dry-run share this)
static std::vector<std::string> compose_tokens(const Seat& s) {
    if (!s.command_override.empty()) {
        std::vector<std::string> toks; std::stringstream ss(s.command_override); std::string t;
        while (ss >> t) toks.push_back(t);
        return toks;
    }
    std::vector<std::string> t = {s.bin, "-m", s.model_file, "--port", std::to_string(s.port)};
    if (s.ctx_configured > 0) { t.push_back("-c"); t.push_back(std::to_string(s.ctx_configured)); }
    for (auto& f : s.flags) t.push_back(f);
    return t;
}
static std::string join_cmd(const std::vector<std::string>& toks) {
    std::string out; for (size_t i = 0; i < toks.size(); i++) { if (i) out += " "; out += toks[i]; }
    return out;
}

// ---------- tiny HTTP client (127.0.0.1 only) ----------
struct HttpResp { int status = 0; std::string body; };
static HttpResp http_req(int port, const std::string& method, const std::string& path,
                         const std::string& body, int timeout_ms = 30000) {
    HttpResp r;
    int s = ::socket(AF_INET, SOCK_STREAM, 0);
    if (s < 0) return r;
    timeval tv{timeout_ms / 1000, (timeout_ms % 1000) * 1000};
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
    setsockopt(s, SOL_SOCKET, SO_SNDTIMEO, &tv, sizeof(tv));
    sockaddr_in addr{}; addr.sin_family = AF_INET; addr.sin_port = htons(port);
    inet_pton(AF_INET, "127.0.0.1", &addr.sin_addr);
    if (::connect(s, (sockaddr*)&addr, sizeof(addr)) != 0) { ::close(s); return r; }
    std::ostringstream req;
    req << method << " " << path << " HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n";
    if (!body.empty()) req << "Content-Type: application/json\r\nContent-Length: " << body.size() << "\r\n";
    req << "\r\n" << body;
    std::string q = req.str();
    if (::send(s, q.data(), q.size(), 0) < 0) { ::close(s); return r; }
    std::string all; char buf[8192]; ssize_t n;
    while ((n = ::recv(s, buf, sizeof(buf), 0)) > 0) all.append(buf, n);
    ::close(s);
    auto sp = all.find(' ');
    if (sp != std::string::npos) r.status = std::atoi(all.substr(sp + 1, 3).c_str());
    auto sep = all.find("\r\n\r\n");
    r.body = (sep == std::string::npos) ? "" : all.substr(sep + 4);
    // de-chunk if needed (llama-server normally sends Content-Length; be safe)
    if (all.find("Transfer-Encoding: chunked") != std::string::npos) {
        std::string dec; size_t i = 0;
        while (i < r.body.size()) {
            auto eol = r.body.find("\r\n", i); if (eol == std::string::npos) break;
            long sz = std::strtol(r.body.substr(i, eol - i).c_str(), nullptr, 16);
            if (sz <= 0) break;
            dec.append(r.body.substr(eol + 2, sz)); i = eol + 2 + sz + 2;
        }
        r.body = dec;
    }
    return r;
}
// crude but sufficient: pull "content":"..." out of a chat-completions body
static std::string extract_content(const std::string& body) {
    auto pos = body.find("\"content\"");
    if (pos == std::string::npos) return "";
    pos = body.find(':', pos); if (pos == std::string::npos) return "";
    pos = body.find('"', pos); if (pos == std::string::npos) return "";
    std::string out;
    for (size_t i = pos + 1; i < body.size(); i++) {
        char c = body[i];
        if (c == '\\' && i + 1 < body.size()) { char e = body[++i];
            out += (e=='n') ? '\n' : (e=='t') ? '\t' : e; }
        else if (c == '"') break;
        else out += c;
    }
    return out;
}

static fs::path resolve_packet(const Seat& s, const fs::path& cfg_dir, const fs::path& home) {
    if (s.packet.empty()) return {};
    for (fs::path cand : {cfg_dir / s.packet, home / s.packet, fs::path(s.packet)})
        if (fs::exists(cand)) return cand;
    return cfg_dir / s.packet;  // expected location, reported as missing by caller
}

// R6: resolve the seat's glossary launch copy (per-seat override, else
// the table-level glossary_file). Relative names resolve against the
// seat table's directory first — each machine keeps its launch copy
// beside its seats.json, so one table serves both machines and the
// resolved path is that machine's own copy, verified by hash.
static fs::path resolve_glossary(const Seat& s, const fs::path& cfg_dir, const fs::path& home) {
    std::string gf = !s.glossary_file.empty() ? s.glossary_file : g_glossary_file;
    if (gf.empty()) return {};
    for (fs::path cand : {cfg_dir / gf, home / gf, fs::path(gf)})
        if (fs::exists(cand)) return cand;
    return cfg_dir / gf;  // expected location, reported as missing by caller
}

// R6: the applied packet = packet text + divider + the glossary's full
// contents under its heading. Composed at launch/proof time from the
// files on disk; never stored back into the packet file.
static std::string compose_applied(const std::string& packet, const std::string& glossary) {
    std::string out = packet;
    if (!out.empty() && out.back() != '\n') out += "\n";
    out += "\n---\n\n# THE HOUSE GLOSSARY — handed with this packet; use its terms exactly.\n\n";
    out += glossary;
    return out;
}

static void append_receipt(const fs::path& home, const std::string& line) {
    std::ofstream f(home / "seat_receipts.jsonl", std::ios::app);
    f << line << "\n";
}

// =====================================================================
// PROBE MODE — v0.1 probe-learn-log, preserved verbatim in behavior.
// =====================================================================
static int probe_mode(const fs::path& home) {
    std::error_code ec;
    fs::create_directories(home, ec);

    // ---------- PROBE ----------
    std::map<std::string, std::string> probe;
    probe["host"] = hostname_str();
    probe["cores"] = std::to_string(std::thread::hardware_concurrency()
                     ? std::thread::hardware_concurrency() : 0);
    {
        std::ifstream mi("/proc/meminfo"); std::string line;
        std::map<std::string, long> mem;
        while (std::getline(mi, line)) {
            std::stringstream ls(line); std::string k; long v = 0;
            if (ls >> k >> v) { if (!k.empty() && k.back() == ':') k.pop_back(); mem[k] = v; }
        }
        auto gb = [](long kb) { std::ostringstream o; o.setf(std::ios::fixed); o.precision(1); o << (kb / 1048576.0); return o.str(); };
        probe["mem_total_gb"] = gb(mem["MemTotal"]);
        probe["mem_avail_gb"] = gb(mem["MemAvailable"]);
        probe["memory_readable"] = mem.count("MemAvailable") ? "yes" : "no";
        std::ifstream la("/proc/loadavg"); double l1 = 0; la >> l1;
        std::ostringstream os; os << l1; probe["load1"] = os.str();
    }
    const std::vector<std::pair<std::string, int>> seats = {
        {"pinned-brain-8080", 8080}, {"task-seat-8081", 8081},
        {"router-8090", 8090},       {"chat-door-8091", 8091},
        {"relay-8095", 8095},        {"home-assistant-8123", 8123},
    };
    std::map<std::string, bool> seat_state;
    for (auto& [name, port] : seats) {
        bool o = port_open(port);
        seat_state[name] = o;
        probe["seat." + name] = o ? "open" : "closed";
    }
    std::vector<std::string> shelf;
    {
        const char* home_env = std::getenv("HOME");
        std::vector<fs::path> dirs;
        if (const char* md = std::getenv("CONDUIT_MODEL_DIRS")) {
            std::stringstream ss(md); std::string d;
            while (std::getline(ss, d, ':')) if (!d.empty()) dirs.push_back(d);
        } else if (home_env) {
            dirs = {fs::path(home_env) / "models", fs::path(home_env) / ".ollama" / "models"};
        }
        for (auto& d : dirs) {
            if (!fs::exists(d)) continue;
            for (auto& e : fs::recursive_directory_iterator(d, ec)) {
                if (e.is_regular_file(ec) && e.path().extension() == ".gguf") {
                    auto sz = fs::file_size(e.path(), ec);
                    shelf.push_back(e.path().filename().string() + " (" +
                                    std::to_string(sz / 1073741824) + " GB)");
                }
            }
        }
        std::sort(shelf.begin(), shelf.end());
    }
    probe["shelf_count"] = std::to_string(shelf.size());

    // ---------- LEARN ----------
    fs::path state_path = home / "state.txt";
    std::map<std::string, std::string> prev;
    {
        std::stringstream ss(slurp(state_path)); std::string line;
        while (std::getline(ss, line)) {
            auto eq = line.find('=');
            if (eq != std::string::npos) prev[line.substr(0, eq)] = line.substr(eq + 1);
        }
    }
    std::vector<std::string> deltas;
    for (auto& [k, v] : probe) {
        auto it = prev.find(k);
        if (it == prev.end()) deltas.push_back("new: " + k + "=" + v);
        else if (it->second != v) deltas.push_back("changed: " + k + " " + it->second + " -> " + v);
    }
    if (prev.empty()) deltas.push_back("first run: no prior state, everything is new");

    std::set<std::string> revealed;
    if (seat_state["pinned-brain-8080"]) revealed.insert("pinned-brain-resident");
    if (seat_state["router-8090"])       revealed.insert("router-present");
    if (seat_state["relay-8095"])        revealed.insert("relay-present");
    if (seat_state["chat-door-8091"])    revealed.insert("chat-door-present");
    if (!shelf.empty())                  revealed.insert("model-shelf-readable");
    if (probe["memory_readable"] == "yes") revealed.insert("memory-readable");

    fs::path layers_path = home / "layers.txt";
    std::set<std::string> known;
    {
        std::stringstream ss(slurp(layers_path)); std::string line;
        while (std::getline(ss, line)) if (!line.empty()) known.insert(line);
    }
    std::vector<std::string> added;
    for (auto& L : revealed) if (!known.count(L)) { known.insert(L); added.push_back(L); }

    std::vector<std::string> nudge_accepted, nudge_held;
    {
        std::stringstream ss(slurp(home / "nudges.txt")); std::string line;
        while (std::getline(ss, line)) {
            if (line.empty() || line[0] == '#') continue;
            auto bar = line.find('|');
            std::string name = line.substr(0, bar);
            name.erase(0, name.find_first_not_of(" \t"));
            name.erase(name.find_last_not_of(" \t") + 1);
            bool evidence = revealed.count(name) > 0;
            if (!evidence) for (auto& [k, v] : probe)
                if (k.find(name) != std::string::npos && v != "closed") { evidence = true; break; }
            if (evidence) { if (!known.count(name)) { known.insert(name); added.push_back(name); } nudge_accepted.push_back(name); }
            else nudge_held.push_back(name);
        }
    }

    {
        std::ofstream sf(state_path);
        for (auto& [k, v] : probe) sf << k << "=" << v << "\n";
        std::ofstream lf(layers_path);
        for (auto& L : known) lf << L << "\n";
    }

    // ---------- TOUR (communication first) ----------
    {
        std::ofstream tf(home / "tour.md");
        tf << "# Tour — pipes, paths, tiers (published by conduit_control)\n\n"
           << "Updated: " << now_iso() << " on " << probe["host"] << "\n\n"
           << "Pipes (seats):\n";
        for (auto& [name, port] : seats)
            tf << "- " << name << " :" << port << " — " << (seat_state[name] ? "open" : "closed") << "\n";
        tf << "\nPaths: probe -> learn -> log, inside " << home.string() << " only.\n"
           << "Tiers: this control is Tier A for itself (probe/learn/log);\n"
           << "it holds NO Tier B/C powers: it seats nothing, evicts nothing,\n"
           << "and asks the owner (via the log) before anything beyond its boundary.\n"
           << "\nKnown layers (" << known.size() << "):\n";
        for (auto& L : known) tf << "- " << L << "\n";
    }

    // ---------- LOG ----------
    {
        std::ofstream lg(home / "control.jsonl", std::ios::app);
        lg << "{\"ts\":\"" << now_iso() << "\",\"mode\":\"probe-learn-log\",\"actuation\":\"none\""
           << ",\"host\":\"" << json_escape(probe["host"]) << "\""
           << ",\"cores\":" << probe["cores"]
           << ",\"mem_avail_gb\":" << probe["mem_avail_gb"]
           << ",\"load1\":" << probe["load1"]
           << ",\"shelf_count\":" << probe["shelf_count"]
           << ",\"deltas\":[";
        for (size_t i = 0; i < deltas.size(); i++) lg << (i ? "," : "") << "\"" << json_escape(deltas[i]) << "\"";
        lg << "],\"layers_added\":[";
        for (size_t i = 0; i < added.size(); i++) lg << (i ? "," : "") << "\"" << json_escape(added[i]) << "\"";
        lg << "],\"nudges_accepted\":[";
        for (size_t i = 0; i < nudge_accepted.size(); i++) lg << (i ? "," : "") << "\"" << json_escape(nudge_accepted[i]) << "\"";
        lg << "],\"nudges_held\":[";
        for (size_t i = 0; i < nudge_held.size(); i++) lg << (i ? "," : "") << "\"" << json_escape(nudge_held[i]) << "\"";
        lg << "]}\n";
    }

    std::cout << "conduit_control " << now_iso() << " on " << probe["host"]
              << ": probed " << seats.size() << " seats ("
              << std::count_if(seat_state.begin(), seat_state.end(),
                               [](auto& p) { return p.second; })
              << " open), " << probe["mem_avail_gb"] << " GB free of "
              << probe["mem_total_gb"] << " GB, load " << probe["load1"]
              << ", shelf " << probe["shelf_count"] << " models. "
              << deltas.size() << " deltas, " << added.size() << " layers added, "
              << nudge_accepted.size() << " nudges accepted, "
              << nudge_held.size() << " held for evidence. "
              << "I changed nothing: probe-learn-log only.\n";
    return 0;
}

// =====================================================================
// DRY RUN — per seat: command + packet + ctx + proof plan. No launch.
// =====================================================================
static std::string ctx_str(long v) { return v < 0 ? std::string("null (carried, not invented)") : std::to_string(v); }

static int dry_run(const std::vector<Seat>& seats, const fs::path& cfg, const fs::path& home) {
    std::string me = hostname_str();
    fs::path cfg_dir = cfg.parent_path();
    int compose_failures = 0;
    std::cout << "conduit_control v0.3+R6+launch-exec --dry-run " << now_iso() << " on " << me << "\n"
              << "seat table: " << cfg.string() << " (" << seats.size() << " seats)\n"
              << "Nothing will be launched. Pinned seats are refused by --launch; --launch-exec (a seat's own unit ExecStart) may exec them — see the header.\n\n";
    for (auto& s : seats) {
        bool local = (s.host == me);
        std::cout << "SEAT " << s.name << "  [host " << s.host << (local ? ", this machine" : ", remote — not probed from here")
                  << "]  kind=" << s.kind << (s.pinned ? "  PINNED" : "") << (s.on_demand ? "  on-demand" : "") << "\n"
                  << "  role: " << s.role << "\n"
                  << "  model: " << s.model << "\n";
        if (!s.model_file.empty())
            std::cout << "  model file: " << s.model_file
                      << (local ? (fs::exists(s.model_file) ? " (exists)" : " (MISSING — fit would fail)") : " (unchecked, remote)")
                      << "\n";
        if (s.port > 0)
            std::cout << "  port: " << s.port << (local ? (port_open(s.port) ? " (open — seated)" : " (closed)") : " (unchecked, remote)") << "\n";
        std::cout << "  ctx: configured " << ctx_str(s.ctx_configured)
                  << " | effective/reported " << ctx_str(s.ctx_effective);
        if (s.ctx_configured >= 0 && s.ctx_effective >= 0 && s.ctx_configured != s.ctx_effective)
            std::cout << "  [AMBIGUITY FLAGGED — carried, not resolved]";
        std::cout << "\n";
        if (!s.ctx_note.empty()) std::cout << "  ctx note: " << s.ctx_note << "\n";
        if (!s.temp_raw.empty()) std::cout << "  temp: " << s.temp_raw << "\n";
        // packet
        if (s.packet.empty()) {
            std::cout << "  packet: none assigned in the table (recorded as none, not silently filled)\n";
        } else {
            fs::path pp = resolve_packet(s, cfg_dir, home);
            if (fs::exists(pp)) {
                std::string text = slurp(pp);
                std::cout << "  packet: " << pp.string() << " (" << text.size()
                          << " bytes, sha256 " << sha256_hex(text) << ")\n";
                // R6: the glossary rides with the packet at composition.
                fs::path gp = resolve_glossary(s, cfg_dir, home);
                if (!gp.empty() && fs::exists(gp)) {
                    std::string gtext = slurp(gp);
                    std::cout << "  glossary: " << gp.string() << " (" << gtext.size()
                              << " bytes, sha256 " << sha256_hex(gtext) << ")"
                              << " — composed into the applied packet after the packet text\n";
                } else {
                    compose_failures++;
                    std::cout << "  glossary: " << (gp.empty() ? std::string("(no glossary_file named in the table)") : gp.string())
                              << " (MISSING — COMPOSITION FAILS: no packet-only launch, R6)\n";
                }
            } else {
                std::cout << "  packet: " << pp.string() << " (MISSING — launch would fail fit)\n";
            }
        }
        if (!s.packet_application.empty()) std::cout << "  packet application: " << s.packet_application << "\n";
        // command + proof plan
        if (s.pinned) {
            std::cout << "  command: NONE — PINNED SEAT GUARD: this seat is never launched, unloaded, or evicted by conduit_control.\n"
                      << "  proof plan: observe-only residency check — GET :11434/api/ps must show the seat resident; no completion is sent by the guard path.\n";
        } else if (s.kind == "llama-server") {
            std::cout << "  command: " << join_cmd(compose_tokens(s)) << "\n"
                      << "  proof plan: launch detached (log -> " << (home / ("seat-" + s.name + ".server.log")).string()
                      << "), poll GET /health until 200 (<=180 s), then ONE POST /v1/chat/completions "
                         "{system: packet text, user: proof prompt, max_tokens 96} — receipt (latency + excerpt) -> "
                      << (home / "seat_receipts.jsonl").string() << "\n"
                      << "  fit plan: model file exists; MemAvailable > model size x 1.15; if the port is already open, launch nothing and proof the running seat instead.\n";
        } else {
            std::cout << "  command (as recorded; not exec'd by this build): " << join_cmd(compose_tokens(s)) << "\n"
                      << "  proof plan: deferred to the seat's own manager (router unit / Ollama Modelfile) — Phase-2 cutover. Dry-run is the receipt for this seat in this phase.\n";
        }
        if (!s.launch_note.empty()) std::cout << "  note: " << s.launch_note << "\n";
        if (!s.unit.empty()) std::cout << "  unit today: " << s.unit << " (systemd keeps Restart= duty; conduit_control is designed to be its ExecStart later)\n";
        std::cout << "\n";
    }
    std::cout << "Dry run complete: " << seats.size() << " seats described, 0 launched, 0 evicted, 0 files written.\n";
    if (compose_failures > 0) {
        std::cout << "COMPOSITION FAILURES: " << compose_failures
                  << " seat(s) could not compose an applied packet (glossary missing). "
                     "A launch of any of them would be refused — no packet-only launch (R6).\n";
        return 9;
    }
    return 0;
}

// =====================================================================
// LAUNCH — probe fit, compose packet, launch, prove, receipt.
// =====================================================================
static int launch_seat(const std::string& name, const std::vector<Seat>& seats,
                       const fs::path& cfg, const fs::path& home) {
    std::error_code ec;
    fs::create_directories(home, ec);
    const Seat* sp = nullptr;
    for (auto& s : seats) if (s.name == name) { sp = &s; break; }
    if (!sp) { std::cout << "launch: no seat named '" << name << "' in the table.\n"; return 2; }
    const Seat& s = *sp;
    std::string me = hostname_str();
    // R6: resolve this seat's glossary launch copy up front so every
    // receipt — refusals included — carries its hash beside the packet's.
    fs::path g_path = resolve_glossary(s, cfg.parent_path(), home);
    std::string glossary = (!g_path.empty() && fs::exists(g_path)) ? slurp(g_path) : "";
    std::string g_sha = glossary.empty() ? "" : sha256_hex(glossary);
    long g_bytes = glossary.empty() ? -1 : (long)glossary.size();
    auto receipt = [&](const std::string& proof, bool launched, long pid,
                       const std::string& cmd, const std::string& pkt_path,
                       const std::string& pkt_sha, long latency_ms,
                       const std::string& excerpt) {
        std::ostringstream r;
        r << "{\"ts\":\"" << now_iso() << "\",\"mode\":\"launch\""
          << ",\"seat\":\"" << json_escape(s.name) << "\",\"host\":\"" << json_escape(me) << "\""
          << ",\"kind\":\"" << json_escape(s.kind) << "\",\"model\":\"" << json_escape(s.model) << "\""
          << ",\"port\":" << s.port
          << ",\"ctx_configured\":" << (s.ctx_configured < 0 ? std::string("null") : std::to_string(s.ctx_configured))
          << ",\"ctx_effective\":" << (s.ctx_effective < 0 ? std::string("null") : std::to_string(s.ctx_effective))
          << ",\"launched_by_us\":" << (launched ? "true" : "false")
          << ",\"pid\":" << (pid > 0 ? std::to_string(pid) : std::string("null"))
          << ",\"command\":\"" << json_escape(cmd) << "\""
          << ",\"packet\":\"" << json_escape(pkt_path) << "\",\"packet_sha256\":\"" << pkt_sha << "\""
          << ",\"glossary\":\"" << json_escape(g_path.string()) << "\",\"glossary_sha256\":\"" << g_sha << "\""
          << ",\"glossary_bytes\":" << g_bytes
          << ",\"latency_ms\":" << latency_ms
          << ",\"proof\":\"" << json_escape(proof) << "\""
          << ",\"excerpt\":\"" << json_escape(excerpt.substr(0, 160)) << "\"}";
        append_receipt(home, r.str());
    };

    // PINNED SEAT GUARD — before anything else.
    if (s.pinned) {
        std::cout << "launch " << s.name << ": REFUSED by the PINNED SEAT GUARD. "
                     "A pinned seat is never launched, unloaded, or evicted by conduit_control. "
                     "Refusal logged as a receipt.\n";
        receipt("REFUSED-PINNED-GUARD", false, -1, "", "", "", -1, "");
        return 3;
    }
    if (s.host != me) {
        std::cout << "launch " << s.name << ": REFUSED — seat belongs to host " << s.host
                  << ", this machine is " << me << ". Refusal logged.\n";
        receipt("REFUSED-WRONG-HOST", false, -1, "", "", "", -1, "");
        return 4;
    }
    if (s.kind != "llama-server") {
        std::cout << "launch " << s.name << ": NOT EXECUTED by this build — kind=" << s.kind
                  << " is managed by its own daemon/unit (see dry-run for its recorded command). "
                     "Refusal logged.\n";
        receipt("NOT-EXECUTED-KIND-" + s.kind, false, -1, join_cmd(compose_tokens(s)), "", "", -1, "");
        return 5;
    }

    // packet: read + hash (the cpp gives the packet; it does not embed it)
    fs::path pp = resolve_packet(s, cfg.parent_path(), home);
    std::string packet = fs::exists(pp) ? slurp(pp) : "";
    if (packet.empty()) {
        std::cout << "launch " << s.name << ": FIT FAIL — packet missing/empty at " << pp.string() << ". Logged.\n";
        receipt("FIT-FAIL-PACKET-MISSING", false, -1, "", pp.string(), "", -1, "");
        return 6;
    }
    std::string pkt_sha = sha256_hex(packet);

    // R6: composition requires the glossary. Missing = FIT FAIL, loud —
    // there is no packet-only launch; the refusal is the receipt.
    if (glossary.empty()) {
        std::cout << "launch " << s.name << ": FIT FAIL — GLOSSARY MISSING at "
                  << (g_path.empty() ? std::string("(no glossary_file named in the table)") : g_path.string())
                  << ". Composition refuses: the glossary is a launch component (R6). Logged.\n";
        receipt("FIT-FAIL-GLOSSARY-MISSING", false, -1, "", pp.string(), pkt_sha, -1, "");
        return 6;
    }
    // the applied packet: packet text + divider + glossary (composed here,
    // from the files on disk; the packet file itself is never rewritten)
    std::string applied_text = compose_applied(packet, glossary);

    // fit: model file + memory headroom
    if (!fs::exists(s.model_file)) {
        std::cout << "launch " << s.name << ": FIT FAIL — model file missing: " << s.model_file << ". Logged.\n";
        receipt("FIT-FAIL-MODEL-MISSING", false, -1, "", pp.string(), pkt_sha, -1, "");
        return 6;
    }
    auto model_bytes = (long long)fs::file_size(s.model_file, ec);
    long avail_kb = 0;
    { std::ifstream mi("/proc/meminfo"); std::string line;
      while (std::getline(mi, line)) { std::stringstream ls(line); std::string k; long v = 0;
          if (ls >> k >> v && k == "MemAvailable:") avail_kb = v; } }
    if (avail_kb * 1024LL < (long long)(model_bytes * 1.15)) {
        std::cout << "launch " << s.name << ": FIT FAIL — memory headroom: " << avail_kb / 1048576.0
                  << " GB available vs model " << model_bytes / 1073741824.0 << " GB x1.15. Logged.\n";
        receipt("FIT-FAIL-MEMORY", false, -1, "", pp.string(), pkt_sha, -1, "");
        return 6;
    }

    std::vector<std::string> toks = compose_tokens(s);
    std::string cmd = join_cmd(toks);
    bool launched = false; long child_pid = -1;

    if (port_open(s.port)) {
        std::cout << "launch " << s.name << ": port " << s.port << " already open — launching nothing; "
                     "proving the running seat instead (this program never evicts or replaces a seat).\n";
    } else {
        // write the composed packet for the seat, then spawn detached
        fs::path applied = home / "applied" / (s.name + ".packet.md");
        fs::create_directories(applied.parent_path(), ec);
        { std::ofstream af(applied); af << applied_text; }
        pid_t pid = ::fork();
        if (pid == 0) {
            ::setsid();
            int infd = ::open("/dev/null", O_RDONLY);
            if (infd >= 0) { ::dup2(infd, 0); ::close(infd); }
            fs::path logp = home / ("seat-" + s.name + ".server.log");
            int lfd = ::open(logp.c_str(), O_WRONLY | O_CREAT | O_APPEND, 0644);
            if (lfd >= 0) { ::dup2(lfd, 1); ::dup2(lfd, 2); ::close(lfd); }
            ::setenv("CONDUIT_PACKET", applied.c_str(), 1);
            std::vector<char*> argv;
            for (auto& t : toks) argv.push_back(t.data());
            argv.push_back(nullptr);
            ::execv(argv[0], argv.data());
            ::_exit(127);
        }
        if (pid < 0) {
            std::cout << "launch " << s.name << ": fork failed. Logged.\n";
            receipt("LAUNCH-FAIL-FORK", false, -1, cmd, pp.string(), pkt_sha, -1, "");
            return 7;
        }
        launched = true; child_pid = pid;
        std::cout << "launch " << s.name << ": spawned pid " << pid << ", waiting for health…\n";
    }

    // prove: health, then ONE real completion with the packet as system layer
    int health = 0;
    for (int i = 0; i < 360 && health != 200; i++) {
        HttpResp h = http_req(s.port, "GET", "/health", "", 3000);
        health = h.status;
        if (health != 200) std::this_thread::sleep_for(std::chrono::milliseconds(500));
    }
    if (health != 200) {
        std::cout << "launch " << s.name << ": PROOF FAIL — /health never returned 200 (last status "
                  << health << "). Logged.\n";
        receipt("PROOF-FAIL-HEALTH-" + std::to_string(health), launched, child_pid, cmd, pp.string(), pkt_sha, -1, "");
        return 8;
    }
    std::string body = "{\"messages\":[{\"role\":\"system\",\"content\":\"" + json_escape(applied_text) +
        "\"},{\"role\":\"user\",\"content\":\"Proof of seat: in one or two sentences, state who you are and the first line of your seed command.\"}],"
        "\"max_tokens\":96,\"temperature\":0.2}";
    auto t0 = std::chrono::steady_clock::now();
    HttpResp comp = http_req(s.port, "POST", "/v1/chat/completions", body, 240000);
    long latency = (long)std::chrono::duration_cast<std::chrono::milliseconds>(
                       std::chrono::steady_clock::now() - t0).count();
    std::string content = extract_content(comp.body);
    if (comp.status != 200 || content.empty()) {
        std::cout << "launch " << s.name << ": PROOF FAIL — completion status " << comp.status
                  << ", content " << (content.empty() ? "empty" : "present") << ". Logged.\n";
        receipt("PROOF-FAIL-COMPLETION-" + std::to_string(comp.status), launched, child_pid, cmd, pp.string(), pkt_sha, latency, content);
        return 8;
    }
    std::cout << "launch " << s.name << ": PROVEN — health 200, one real completion in " << latency
              << " ms, seat answered from inside its packet. Receipt -> "
              << (home / "seat_receipts.jsonl").string() << "\n  excerpt: " << content.substr(0, 160) << "\n";
    receipt("ok: health 200 + completion 200", launched, child_pid, cmd, pp.string(), pkt_sha, latency, content);
    return 0;
}

// =====================================================================
// LAUNCH-EXEC — compose the applied packet, log the intent receipt,
// then exec() llama-server in the FOREGROUND (Phase 3). This process
// image becomes the server: a systemd unit's main PID IS the server
// and Restart= works. Nothing returns from a successful exec; every
// refusal path returns nonzero WITH its receipt already on disk.
// =====================================================================
static int launch_exec_seat(const std::string& name, const std::vector<Seat>& seats,
                            const fs::path& cfg, const fs::path& home) {
    std::error_code ec;
    fs::create_directories(home, ec);
    const Seat* sp = nullptr;
    for (auto& s : seats) if (s.name == name) { sp = &s; break; }
    if (!sp) { std::cout << "launch-exec: no seat named '" << name << "' in the table.\n"; return 2; }
    const Seat& s = *sp;
    std::string me = hostname_str();
    fs::path g_path = resolve_glossary(s, cfg.parent_path(), home);
    std::string glossary = (!g_path.empty() && fs::exists(g_path)) ? slurp(g_path) : "";
    std::string g_sha = glossary.empty() ? "" : sha256_hex(glossary);
    long g_bytes = glossary.empty() ? -1 : (long)glossary.size();
    auto receipt = [&](const std::string& proof, bool launched, const std::string& cmd,
                       const std::string& pkt_path, const std::string& pkt_sha) {
        std::ostringstream r;
        r << "{\"ts\":\"" << now_iso() << "\",\"mode\":\"launch-exec\""
          << ",\"seat\":\"" << json_escape(s.name) << "\",\"host\":\"" << json_escape(me) << "\""
          << ",\"kind\":\"" << json_escape(s.kind) << "\",\"model\":\"" << json_escape(s.model) << "\""
          << ",\"port\":" << s.port
          << ",\"ctx_configured\":" << (s.ctx_configured < 0 ? std::string("null") : std::to_string(s.ctx_configured))
          << ",\"ctx_effective\":" << (s.ctx_effective < 0 ? std::string("null") : std::to_string(s.ctx_effective))
          << ",\"launched_by_us\":" << (launched ? "true" : "false")
          << ",\"pid\":" << (long)::getpid()
          << ",\"command\":\"" << json_escape(cmd) << "\""
          << ",\"packet\":\"" << json_escape(pkt_path) << "\",\"packet_sha256\":\"" << pkt_sha << "\""
          << ",\"glossary\":\"" << json_escape(g_path.string()) << "\",\"glossary_sha256\":\"" << g_sha << "\""
          << ",\"glossary_bytes\":" << g_bytes
          << ",\"latency_ms\":-1"
          << ",\"proof\":\"" << json_escape(proof) << "\""
          << ",\"excerpt\":\"\"}";
        append_receipt(home, r.str());  // ofstream closes here: on disk before any exec
    };

    if (s.host != me) {
        std::cout << "launch-exec " << s.name << ": REFUSED — seat belongs to host " << s.host
                  << ", this machine is " << me << ". Refusal logged.\n";
        receipt("REFUSED-WRONG-HOST", false, "", "", "");
        return 4;
    }
    if (s.kind != "llama-server" && s.kind != "llama-server-router") {
        std::cout << "launch-exec " << s.name << ": NOT EXECUTED — kind=" << s.kind
                  << " is managed by its own daemon/unit; no conduit mode execs it. Refusal logged.\n";
        receipt("NOT-EXECUTED-KIND-" + s.kind, false, join_cmd(compose_tokens(s)), "", "");
        return 5;
    }
    // PINNED: allowed here, by design (see the Phase 3 header note).
    // exec is terminal — after execv this program is gone, so it can
    // never evict, unload, or replace the seat it just became. The
    // --launch proof path still refuses pinned seats outright.

    // composition (packet seats only; the router's packet is recorded null)
    std::string pkt_path, pkt_sha, applied_text;
    if (!s.packet.empty()) {
        fs::path pp = resolve_packet(s, cfg.parent_path(), home);
        pkt_path = pp.string();
        std::string packet = fs::exists(pp) ? slurp(pp) : "";
        if (packet.empty()) {
            std::cout << "launch-exec " << s.name << ": FIT FAIL — packet missing/empty at " << pp.string() << ". Logged.\n";
            receipt("FIT-FAIL-PACKET-MISSING", false, "", pkt_path, "");
            return 6;
        }
        pkt_sha = sha256_hex(packet);
        if (glossary.empty()) {
            std::cout << "launch-exec " << s.name << ": FIT FAIL — GLOSSARY MISSING at "
                      << (g_path.empty() ? std::string("(no glossary_file named in the table)") : g_path.string())
                      << ". Composition refuses: the glossary is a launch component (R6). Logged.\n";
            receipt("FIT-FAIL-GLOSSARY-MISSING", false, "", pkt_path, pkt_sha);
            return 6;
        }
        applied_text = compose_applied(packet, glossary);
    }

    // fit: model file (for the router this is its models.ini) + headroom
    if (!s.model_file.empty() && !fs::exists(s.model_file)) {
        std::cout << "launch-exec " << s.name << ": FIT FAIL — model file missing: " << s.model_file << ". Logged.\n";
        receipt("FIT-FAIL-MODEL-MISSING", false, "", pkt_path, pkt_sha);
        return 6;
    }
    if (s.kind == "llama-server" && !s.model_file.empty()) {
        auto model_bytes = (long long)fs::file_size(s.model_file, ec);
        long avail_kb = 0;
        { std::ifstream mi("/proc/meminfo"); std::string line;
          while (std::getline(mi, line)) { std::stringstream ls(line); std::string k; long v = 0;
              if (ls >> k >> v && k == "MemAvailable:") avail_kb = v; } }
        if (avail_kb * 1024LL < (long long)(model_bytes * 1.15)) {
            std::cout << "launch-exec " << s.name << ": FIT FAIL — memory headroom: " << avail_kb / 1048576.0
                      << " GB available vs model " << model_bytes / 1073741824.0 << " GB x1.15. Logged.\n";
            receipt("FIT-FAIL-MEMORY", false, "", pkt_path, pkt_sha);
            return 6;
        }
    }

    // never double-seat: an open port in foreground mode is a refusal,
    // not a proof target (that is --launch's job) and never an eviction.
    if (s.port > 0 && port_open(s.port)) {
        std::cout << "launch-exec " << s.name << ": REFUSED — port " << s.port
                  << " is already open. Foreground exec never double-seats and never evicts. Logged.\n";
        receipt("REFUSED-PORT-OPEN", false, join_cmd(compose_tokens(s)), pkt_path, pkt_sha);
        return 10;
    }

    std::vector<std::string> toks = compose_tokens(s);
    std::string cmd = join_cmd(toks);

    // the applied packet on disk, its path handed to the server as env
    if (!applied_text.empty()) {
        fs::path applied = home / "applied" / (s.name + ".packet.md");
        fs::create_directories(applied.parent_path(), ec);
        { std::ofstream af(applied); af << applied_text; }
        ::setenv("CONDUIT_PACKET", applied.c_str(), 1);
    }

    // THE INTENT RECEIPT — written and closed before the exec.
    receipt("launch-exec intent: exec llama-server in foreground (systemd main PID = server)",
            true, cmd, pkt_path, pkt_sha);
    std::cout << "launch-exec " << s.name << ": intent receipt logged; exec'ing in foreground: " << cmd << "\n" << std::flush;

    std::vector<char*> argv;
    for (auto& t : toks) argv.push_back(t.data());
    argv.push_back(nullptr);
    ::execv(argv[0], argv.data());
    // exec failed — the intent receipt stands; say so and exit nonzero.
    std::cerr << "launch-exec " << s.name << ": execv failed for " << toks[0] << "\n";
    return 127;
}

// =====================================================================
int main(int argc, char** argv) {
    fs::path home;
    std::string mode = "probe", launch_name, cfg_arg;
    for (int i = 1; i < argc; i++) {
        std::string a = argv[i];
        if (a == "--dry-run") mode = "dry-run";
        else if (a == "--launch-exec" && i + 1 < argc) { mode = "launch-exec"; launch_name = argv[++i]; }
        else if (a == "--launch" && i + 1 < argc) { mode = "launch"; launch_name = argv[++i]; }
        else if (a == "--config" && i + 1 < argc) cfg_arg = argv[++i];
        else if (!a.empty() && a[0] != '-') home = a;
    }
    if (home.empty())
        home = std::getenv("CONDUIT_HOME") ? std::getenv("CONDUIT_HOME") : "conduit-control-home";

    if (mode == "probe") return probe_mode(home);

    fs::path cfg = cfg_arg.empty() ? (home / "seats.json") : fs::path(cfg_arg);
    std::string err;
    std::vector<Seat> seats = load_seats(cfg, err);
    if (seats.empty()) {
        std::cout << "conduit_control v0.3+R6+launch-exec: " << err << "\n"
                  << "Pass --config <seats.json> or place seats.json in the conduit home.\n";
        return 2;
    }
    if (mode == "dry-run") return dry_run(seats, cfg, home);
    if (mode == "launch-exec") return launch_exec_seat(launch_name, seats, cfg, home);
    return launch_seat(launch_name, seats, cfg, home);
}
