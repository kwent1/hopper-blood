# Closed source-owned package-static nested String list

The original Hopper captures 220 and 221 use an initialized package-static
nonfinal reference and two static nested-class methods:

```java
static class Names {
    static List<String> all = new ArrayList<>();
    static void add(String name) { all.add(name); }
    static String last() { return all.get(all.size() - 1); }
}
```

Both callbacks add before observing the last element. The existing
retained nested list implementation required every field to be explicitly
private static final; the original valid declarations therefore remained
TODO even with the omitted imports resolved.

The new source proof retains the established private-final route and adds
a separate, bounded profile for the exact package-static reference shape:

- A complete supplied source set, one exact static nonpublic nested class
  field, ordinary imported `java.util.List<String>` /`ArrayList<String>`,
  a fresh zero-argument `ArrayList` initializer, and one exact field
  declarator. The package-static binding is nonfinal in Java, but all
  actual source occurrences are accounted for through its field ID.
- Precisely two source-proven methods: one pushes its exact nonnull String
  parameter and returns void; the other returns the final element through
  the same field ID and exact `size() - 1` expression. All other operations,
  extra methods, incomplete owner resolution, aliases, reference writes,
  exposed fields, method references, dynamic construction, static imports
  and recognized reflection mechanisms remain refused. String spellings
  matching reflective owner/field names are conservatively withheld.
- All recognized external calls must be class-qualified, statically resolved
  and inside the same closed tick callback. The callback begins with no
  proved nonempty invariant; each `last` observation requires a completed
  earlier `add` in that callback. A captured, alternative external caller,
  read-before-add or an unknown/partial callback cannot establish ownership.
- The internal class-writer source projection changes the one backing
  reference's declaration to private static final only after the complete
  source proof is established. Java method bodies and initializer are taken
  from their exact AST ranges; the supplied source is never modified.
- The resulting class module is staged, not immediately emitted. It and
  its Kept storage are committed only alongside the exact complete
  previously inert callback replacement, including the Sunrise projection
  check. Thus a callback refusal cannot leave behind a newly introduced
  half-ported class. Existing explicit private-final behavior is unchanged.

This is not a general Java collection alias/mutation model. The proof
covers closed nonnull String pushes and last-element reads, with the
ordinary retained list behavior of the existing class writer. No arbitrary
reference rebinding, external code, JDK memory exhaustion equivalence or
game/loader threading behavior is claimed.

## Replay

`promoted-retained-list-original.json` preserves raw requests 220–223;
raw missing-import requests remain refusals. The original proper-import
variants add only the specific omitted Java/Fabric/Minecraft class
imports, not private/final modifiers. The original two unsafe/captured
variants remain unchanged.

`promoted_retained_list_replay.py` compares actual original Rust core,
baseline native Blood, separately linked new Blood and default native
frontend, with fallback unavailable. Its Java runner executes the actual
JDK `ArrayList` and exact source callback through minimal recording Fabric
lifecycle/host stubs; the generated Rust runner uses the exact emitted
class, callback, and stock `core/src/convert/classes/kept.txt`. State size,
last String, host pause-call order, and chat output are compared across
repeated inputs, separately in debug and optimized Rust. Both pinned
SDK ClientHost typechecks are also performed; the SDK-linked/game runtime
is not claimed.

The final native default frontend replays 51/51 cases exactly against
the separately linked release backend with the Rust fallback unavailable.
Six complete positives are newly emitted; 21 historical complete
core/frontend reports and 24 additional guard/raw reports are unchanged.
Actual raw requests 220 and 221 remain 0/3 and 0/2; the exact proper-import
requests now emit 3/3 each and their one retained module. Original Rust
also converted 3/3; the new proper-import hooks/counts/state projections
are byte-identical except class bytes (Java-width wrapping and a separated
owned String push). The original 222/223 raw and proper-import requests
remain inert, with no newly promoted class.

All six positive Java fixtures run 257 ticks plus the initial state
observation (1,548 state/chat/pause snapshots per target). Every
corresponding emitted Rust recording trace matches, both debug and
optimized (6,192 matching observations across the target/build modes).
The exact original Rust class+hook on the two actual proper-import
captures is also independently executed against the same JVM traces
(2,064 observations across target/build modes). Both real SDK ClientHost
source typechecks pass for six cases each. The final actual native-release
focused suite passes 3/3 test groups, including the rename, previous
private-final projection, exact capture shapes and 16 refusal scenarios.
The actual package check passes.

See `promoted-retained-list-results.json` for exact source/binary hashes,
case-by-case outputs and test evidence.
