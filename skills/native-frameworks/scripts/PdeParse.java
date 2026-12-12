// Syntax-only check for Processing .pde files using the JDK's own parser (no Processing jar).
// Each .pde is wrapped the way Processing's preprocessor roughly does it (imports hoisted,
// everything else inside a class) and then only PARSED, never type-checked. So it catches
// missing braces/semicolons/bad expressions, but NOT unknown functions, wrong argument types,
// or Processing-only syntax such as #RRGGBB colour literals (avoid those in examples).
// Reported line numbers assume all imports sit at the top of the .pde (the normal layout).
// Usage: java PdeParse.java file.pde [...]
import com.sun.source.util.JavacTask;
import java.net.URI;
import java.nio.file.*;
import java.util.*;
import javax.tools.*;

public class PdeParse {
  public static void main(String[] args) throws Exception {
    JavaCompiler jc = ToolProvider.getSystemJavaCompiler();
    int failures = 0;
    for (String path : args) {
      List<String> imports = new ArrayList<>(), body = new ArrayList<>();
      for (String line : Files.readAllLines(Path.of(path)))
        (line.trim().startsWith("import ") ? imports : body).add(line);
      StringBuilder sb = new StringBuilder();
      for (String imp : imports) sb.append(imp).append("\n");
      String src = sb + "class Sketch {\n" + String.join("\n", body) + "\n}\n";
      JavaFileObject jfo = new SimpleJavaFileObject(URI.create("string:///Sketch.java"), JavaFileObject.Kind.SOURCE) {
        @Override public CharSequence getCharContent(boolean ignore) { return src; }
      };
      DiagnosticCollector<JavaFileObject> diags = new DiagnosticCollector<>();
      JavacTask task = (JavacTask) jc.getTask(null, null, diags, List.of("-proc:none"), null, List.of(jfo));
      task.parse();
      List<Diagnostic<? extends JavaFileObject>> errs = new ArrayList<>();
      for (Diagnostic<? extends JavaFileObject> d : diags.getDiagnostics())
        if (d.getKind() == Diagnostic.Kind.ERROR) errs.add(d);
      if (errs.isEmpty()) System.out.println("OK   " + path + " (parse only)");
      else {
        failures++;
        System.out.println("FAIL " + path);
        for (Diagnostic<? extends JavaFileObject> d : errs)
          System.out.println("  line " + (d.getLineNumber() - 1) + ": " + d.getMessage(null));
      }
    }
    System.exit(failures == 0 ? 0 : 1);
  }
}
