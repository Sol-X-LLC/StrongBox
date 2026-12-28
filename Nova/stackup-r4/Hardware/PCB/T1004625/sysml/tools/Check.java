// Syntax + semantic check of a SysML v2 textual file with the OMG SysML v2 Pilot Implementation
// (jupyter-sysml-kernel-<ver>-all.jar). Usage: java -cp <jar> Check.java <sysml.library dir> <file.sysml>...
// Exit 0 = no errors, 2 = errors, 1 = usage/exception.
import java.nio.file.*; import java.util.*;
import org.omg.sysml.interactive.*; import org.eclipse.xtext.validation.Issue;
public class Check {
  public static void main(String[] a) throws Exception {
    if (a.length < 2) { System.err.println("usage: Check <libdir> <file>..."); System.exit(1); }
    SysMLInteractive s = SysMLInteractive.createInstance();
    s.loadLibrary(a[0].endsWith("/") ? a[0] : a[0] + "/");
    int bad = 0;
    for (int i = 1; i < a.length; i++) {
      String src = Files.readString(Path.of(a[i]));
      SysMLInteractiveResult r = s.process(src);
      if (r.getException() != null) { System.out.println(a[i] + ": EXCEPTION " + r.formatException()); bad++; continue; }
      List<Issue> syn = r.getSyntaxErrors(), sem = r.getSemanticErrors(), w = r.getWarnings();
      System.out.println(a[i] + ": syntax_errors=" + syn.size() + " semantic_errors=" + sem.size() + " warnings=" + w.size());
      for (Issue x : r.getIssues()) System.out.println("  " + x.getSeverity() + " line " + x.getLineNumber() + ": " + x.getMessage());
      if (r.hasErrors()) bad++;
    }
    System.exit(bad == 0 ? 0 : 2);
  }
}
