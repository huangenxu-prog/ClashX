"""Apply the iOS profile picker patch to the pinned Clash-Client checkout."""
from pathlib import Path
import sys

root = Path(sys.argv[1])
p = root / "apple/ClashClient/Sources/ConfigUI/AddProfileView.swift"
s = p.read_text()
old = """            .fileImporter(isPresented: $showsImporter,
                          allowedContentTypes: [.yaml, .plainText, .data],
                          allowsMultipleSelection: false) { result in
                importFile(result)
            }"""
new = """#if os(iOS)
            .sheet(isPresented: $showsImporter) {
                ClashXCopyProfilePicker { urls in
                    showsImporter = false
                    if !urls.isEmpty { importFile(.success(urls)) }
                }
            }
#else
""" + old + """
#endif"""
if s.count(old) != 1:
    raise SystemExit("Unexpected upstream importer; refusing to patch")
s = s.replace(old, new)
s += """

#if os(iOS)
import UIKit

private struct ClashXCopyProfilePicker: UIViewControllerRepresentable {
    let completion: ([URL]) -> Void

    func makeCoordinator() -> Coordinator { Coordinator(completion: completion) }

    func makeUIViewController(context: Context) -> UIDocumentPickerViewController {
        let picker = UIDocumentPickerViewController(
            forOpeningContentTypes: [.yaml, .plainText, .data],
            asCopy: true
        )
        picker.allowsMultipleSelection = false
        picker.delegate = context.coordinator
        return picker
    }

    func updateUIViewController(_ controller: UIDocumentPickerViewController, context: Context) {}

    final class Coordinator: NSObject, UIDocumentPickerDelegate {
        let completion: ([URL]) -> Void
        init(completion: @escaping ([URL]) -> Void) { self.completion = completion }
        func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
            completion(urls)
        }
        func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) {
            completion([])
        }
    }
}
#endif
"""
p.write_text(s)
print("ClashX copy-mode profile picker applied")
