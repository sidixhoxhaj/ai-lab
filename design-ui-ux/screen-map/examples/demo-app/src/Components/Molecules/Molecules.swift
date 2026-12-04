import SwiftUI

public struct ListRow: View { public var body: some View { HStack { TitleLabel() } } }
public struct SearchField: View { public var body: some View { TextField("s", text: .constant("")) } }
public struct SettingsToggle: View { public var body: some View { Toggle("t", isOn: .constant(true)) } }
