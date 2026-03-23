import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;

public class QueryUuidRefs extends GhidraScript {
    private String fmtRef(Address from) {
        Function func = getFunctionContaining(from);
        if (func != null) {
            return from + " in " + func.getName();
        }
        return from.toString();
    }

    @Override
    protected void run() throws Exception {
        long[] targets = new long[] {
            0x080136d0L,
            0x080136dcL,
            0x080136f8L,
            0x08013700L,
            0x0801370cL,
            0x08013724L,
        };

        for (long value : targets) {
            Address addr = toAddr(value);
            println("TARGET " + addr);
            Data data = getDataContaining(addr);
            if (data != null) {
                println("  DATA " + data.getAddress() + " " + data);
            }

            boolean any = false;
            Reference[] refs = getReferencesTo(addr);
            for (Reference ref : refs) {
                any = true;
                println("  REF " + fmtRef(ref.getFromAddress()) + " -> " + addr +
                    " type=" + ref.getReferenceType());
            }
            if (!any) {
                println("  REFS none");
            }
        }
    }
}
