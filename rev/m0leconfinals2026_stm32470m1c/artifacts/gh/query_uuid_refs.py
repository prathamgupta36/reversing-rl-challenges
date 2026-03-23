from ghidra.program.model.symbol import RefType


def fmt_ref(addr):
    func = getFunctionContaining(addr)
    if func:
        return "%s in %s" % (addr, func.getName())
    return str(addr)


targets = [
    0x080136d0,
    0x080136dc,
    0x080136f8,
    0x08013700,
    0x0801370c,
    0x08013724,
]

for value in targets:
    addr = toAddr(value)
    data = getDataContaining(addr)
    print("TARGET %s" % addr)
    if data:
        print("  DATA %s %r" % (data.getAddress(), data))
    refs = list(getReferencesTo(addr))
    if not refs:
        print("  REFS none")
        continue
    for ref in refs:
        from_addr = ref.getFromAddress()
        print(
            "  REF %s -> %s type=%s"
            % (fmt_ref(from_addr), addr, ref.getReferenceType())
        )
