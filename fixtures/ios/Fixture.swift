import UIKit

@main
class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?

    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions options: [UIApplication.LaunchOptionsKey: Any]?
    ) -> Bool {
        let appWindow = UIWindow(frame: UIScreen.main.bounds)
        appWindow.rootViewController = FixtureViewController()
        appWindow.makeKeyAndVisible()
        window = appWindow
        return true
    }
}

final class FixtureViewController: UIViewController {
    private let status = UILabel()
    private let note = UITextField()
    private let remember = UISwitch()

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = UIColor(red: 0.10, green: 0.17, blue: 0.26, alpha: 1)

        let stack = UIStackView()
        stack.axis = .vertical
        stack.spacing = 16
        stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        NSLayoutConstraint.activate([
            stack.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor, constant: 32),
            stack.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 24),
            stack.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -24),
        ])

        let title = UILabel()
        title.text = "Lab Fixture"
        title.textColor = .white
        title.font = .systemFont(ofSize: 22, weight: .semibold)
        stack.addArrangedSubview(title)

        status.text = "BEFORE"
        status.textColor = .white
        status.font = .systemFont(ofSize: 18)
        status.accessibilityIdentifier = "Status"
        status.isAccessibilityElement = true
        stack.addArrangedSubview(status)

        note.placeholder = "Type a note"
        note.borderStyle = .roundedRect
        note.accessibilityLabel = "Note"
        note.accessibilityIdentifier = "Note"
        stack.addArrangedSubview(note)

        let rememberRow = UIStackView()
        rememberRow.axis = .horizontal
        rememberRow.spacing = 12
        let rememberLabel = UILabel()
        rememberLabel.text = "Remember state"
        rememberLabel.textColor = .white
        remember.accessibilityLabel = "Remember"
        remember.accessibilityIdentifier = "Remember"
        rememberRow.addArrangedSubview(rememberLabel)
        rememberRow.addArrangedSubview(remember)
        stack.addArrangedSubview(rememberRow)

        let apply = UIButton(type: .system)
        apply.setTitle("Apply", for: .normal)
        apply.titleLabel?.font = .systemFont(ofSize: 18, weight: .medium)
        apply.accessibilityLabel = "Apply"
        apply.accessibilityIdentifier = "Apply"
        apply.addTarget(self, action: #selector(applyNote), for: .touchUpInside)
        stack.addArrangedSubview(apply)

        let reset = UIButton(type: .system)
        reset.setTitle("Reset", for: .normal)
        reset.titleLabel?.font = .systemFont(ofSize: 18)
        reset.accessibilityLabel = "Reset"
        reset.accessibilityIdentifier = "Reset"
        reset.addTarget(self, action: #selector(resetAll), for: .touchUpInside)
        stack.addArrangedSubview(reset)
    }

    @objc private func applyNote() {
        let typed = note.text ?? ""
        status.text = "AFTER: " + (typed.isEmpty ? "no note" : typed)
    }

    @objc private func resetAll() {
        note.text = ""
        remember.setOn(false, animated: false)
        status.text = "BEFORE"
    }
}
