import SwiftUI
import UniformTypeIdentifiers
#if os(iOS)
import UIKit

private struct CopiedDocumentPicker: UIViewControllerRepresentable {
    let types: [UTType]
    let multiple: Bool
    let finish: ([URL]?) -> Void

    func makeCoordinator() -> Coordinator { Coordinator(finish) }

    func makeUIViewController(context: Context) -> UIDocumentPickerViewController {
        let picker = UIDocumentPickerViewController(forOpeningContentTypes: types, asCopy: true)
        picker.delegate = context.coordinator
        picker.allowsMultipleSelection = multiple
        return picker
    }

    func updateUIViewController(_ picker: UIDocumentPickerViewController, context: Context) {}

    final class Coordinator: NSObject, UIDocumentPickerDelegate {
        private let finish: ([URL]?) -> Void
        init(_ finish: @escaping ([URL]?) -> Void) { self.finish = finish }

        func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
            finish(urls)
        }

        func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) {
            finish(nil)
        }
    }
}
#endif

extension View {
    func clashXFileImporter(isPresented: Binding<Bool>, allowedContentTypes: [UTType],
                            allowsMultipleSelection: Bool,
                            onCompletion: @escaping (Result<[URL], Error>) -> Void) -> some View {
#if os(iOS)
        sheet(isPresented: isPresented) {
            CopiedDocumentPicker(types: allowedContentTypes, multiple: allowsMultipleSelection) { urls in
                isPresented.wrappedValue = false
                if let urls, !urls.isEmpty { onCompletion(.success(urls)) }
            }
        }
#else
        fileImporter(isPresented: isPresented, allowedContentTypes: allowedContentTypes,
                     allowsMultipleSelection: allowsMultipleSelection, onCompletion: onCompletion)
#endif
    }
}
