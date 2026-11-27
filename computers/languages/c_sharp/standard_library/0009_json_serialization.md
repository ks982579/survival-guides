# C# JSON Serialization

Turn objects into JSON and back with `System.Text.Json`. XmlSerializer at the end.

Serialization turns a live object graph into bytes in a format such as JSON or XML. Deserialization is the reverse. An object graph is a set of objects linked by references.

## Namespaces

| Type | Namespace |
|---|---|
| `JsonSerializer`, `JsonSerializerOptions`, `JsonNamingPolicy`, `JsonException` | `System.Text.Json` |
| `[JsonInclude]`, `[JsonIgnore]`, `[JsonPropertyName]`, `JsonIgnoreCondition` | `System.Text.Json.Serialization` |
| `JsonSchemaExporter` (.NET 9+) | `System.Text.Json.Schema` |
| `XmlSerializer`, `[XmlAttribute]` | `System.Xml.Serialization` |

File-based apps: reflection-based serialization (the other mode is [source generation](../language/0017_source_generators.md)) throws `InvalidOperationException: Reflection-based serialization has been disabled for this application`. Add `#:property PublishAot=false`. See [general info](../0000_general_info.md).

Newtonsoft.Json (Json.NET) is a separate NuGet package. `System.Text.Json` ships with .NET.

## Serialize and deserialize

```csharp
#:property PublishAot=false
using System.Text.Json;
using System.Text.Json.Serialization;

Book book = new("C# 14 and .NET 10")
{
    Author = "Mark J Price",
    PublishDate = new(2025, 11, 11),
    Pages = 823,
};

string json = JsonSerializer.Serialize(book);
Console.WriteLine(json);
// {"Title":"C# 14 and .NET 10","Author":"Mark J Price","PublishDate":"2025-11-11T00:00:00"}

Book? back = JsonSerializer.Deserialize<Book>(json);
Console.WriteLine($"{back?.Title} | {back?.Author} | {back?.Pages}"); // C# 14 and .NET 10 | Mark J Price | 0

public class Book
{
    public Book(string title) => Title = title;
    public string Title { get; set; }
    public string? Author { get; set; }
    [JsonInclude] public DateTime PublishDate; // field: opted in
    public ushort Pages;                       // field: ignored by default
}
```

`new("C# 14 and .NET 10") { Author = ... }`: target-typed `new` calls the constructor, then the object initializer `{ ... }` sets the members.

Defaults:

| Default | Change with |
|---|---|
| Public properties only. Fields ignored. | `[JsonInclude]` on a member, or `IncludeFields = true` |
| Names match the .NET names (`Title`) | A naming policy: `PropertyNamingPolicy = JsonNamingPolicy.CamelCase`. Or `[JsonPropertyName("x")]` |
| Name matching is case-sensitive when reading | `PropertyNameCaseInsensitive = true` |
| Minified, no whitespace | `WriteIndented = true` |
| Uses a public parameterless constructor | A class whose only constructor has parameters uses that one (parameter names must match property names) |

`Book` above has no parameterless constructor. Deserialization still works: its only constructor takes `title`.

Bad JSON throws `JsonException`.

## Options

```csharp
JsonSerializerOptions options = new()
{
    IncludeFields = true,
    WriteIndented = true,
    PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
};
Console.WriteLine(JsonSerializer.Serialize(book, options));
// {
//   "title": "C# 14 and .NET 10",
//   "author": "Mark J Price",
//   "publishDate": "2025-11-11T00:00:00",
//   "pages": 823
// }
```

Case sensitivity bites on input from JavaScript (camelCase). `"""..."""` is a raw string literal: `"` inside needs no escaping.

```csharp
string camel = """{"title":"T","author":"A"}""";
Console.WriteLine(JsonSerializer.Deserialize<Book>(camel)?.Author ?? "null"); // null
var ci = new JsonSerializerOptions { PropertyNameCaseInsensitive = true };
Console.WriteLine(JsonSerializer.Deserialize<Book>(camel, ci)?.Author);       // A
Console.WriteLine(JsonSerializer.Deserialize<Book>(camel, JsonSerializerOptions.Web)?.Author); // A
```

`JsonSerializerOptions.Web` (.NET 9+) = the ASP.NET Core defaults: camelCase names, case-insensitive reading, numbers readable from strings.

Reuse one options instance. Do not create a new one per call.

## Attributes

```csharp
Console.WriteLine(JsonSerializer.Serialize(new Tagged { Name = "n", Secret = "s", Missing = null },
    new JsonSerializerOptions { DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull }));
// {"full_name":"n"}

public class Tagged
{
    [JsonPropertyName("full_name")] public string? Name { get; set; }
    [JsonIgnore] public string? Secret { get; set; }
    public string? Missing { get; set; }
}
```

## Files and streams

`SerializeAsync` and `DeserializeAsync` work on a `Stream` directly. JSON is written as UTF-8.

`await using` is the async using statement: when control leaves the block, it awaits `DisposeAsync`.

```csharp
List<Book> list = [new("A"), new("B")];
await using (FileStream fs = File.Create("books.json"))
{
    await JsonSerializer.SerializeAsync(fs, list);
}
await using (FileStream fs = File.OpenRead("books.json"))
{
    List<Book>? loaded = await JsonSerializer.DeserializeAsync<List<Book>>(fs);
    Console.WriteLine(loaded?.Count); // 2
}
```

## JSON schema (.NET 9+)

```csharp
using System.Text.Json.Schema;

Console.WriteLine(JsonSchemaExporter.GetJsonSchemaAsNode(JsonSerializerOptions.Default, typeof(Tagged)).ToJsonString());
// {"type":["object","null"],"properties":{"full_name":{"type":["string","null"]},"Missing":{"type":["string","null"]}}}
```

## XML: `XmlSerializer`

Same idea, XML format. More verbose than JSON. Two rules differ from `System.Text.Json`:

- Only public fields and properties. A `protected` property is skipped.
- The type **must** have a public parameterless constructor.

```csharp
#:property PublishAot=false
using System.Xml.Serialization;

List<Person> people = [new(30_000M) { FirstName = "Alice", DateOfBirth = new(1974, 3, 14) }];
XmlSerializer xs = new(typeof(List<Person>));
using (FileStream fs = File.Create("people.xml")) xs.Serialize(fs, people);
Console.WriteLine(File.ReadAllText("people.xml"));
// <?xml version="1.0" encoding="utf-8"?>
// <ArrayOfPerson xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema">
//   <Person fname="Alice" dob="1974-03-14T00:00:00" />
// </ArrayOfPerson>

using (FileStream fs = File.OpenRead("people.xml"))
{
    var loaded = xs.Deserialize(fs) as List<Person>;
    Console.WriteLine(loaded?[0].FirstName); // Alice
}

public class Person
{
    public Person() { } // required by XmlSerializer
    public Person(decimal salary) => Salary = salary;
    [XmlAttribute("fname")] public string? FirstName { get; set; }
    [XmlAttribute("dob")] public DateTime DateOfBirth { get; set; }
    protected decimal Salary { get; set; } // not serialized
}
```

Without the parameterless constructor: `InvalidOperationException: Person cannot be serialized because it does not have a parameterless constructor.`

`[XmlAttribute]` writes a property as an XML attribute instead of a child element. Smaller output.

## Questions

> [!question]
> A `Book` has a public field `Pages`. It is missing from the JSON. Why, and how do you fix it?

> [!answer]-
> `System.Text.Json` ignores fields by default. Add `[JsonInclude]` to the field, or set `IncludeFields = true`.

> [!question]
> JSON from a browser has `"author"`. Your property is `Author`. After `Deserialize`, `Author` is `null`. Why?

> [!answer]-
> Name matching is case-sensitive by default. Set `PropertyNameCaseInsensitive = true`, or use `JsonSerializerOptions.Web`.

> [!question]
> How do you make `System.Text.Json` write `"publishDate"` for a property named `PublishDate`?

> [!answer]-
> `PropertyNamingPolicy = JsonNamingPolicy.CamelCase`, or `[JsonPropertyName("publishDate")]` on the property.

> [!question]
> `JsonSerializer.Serialize` throws "Reflection-based serialization has been disabled" in a file-based app. Fix?

> [!answer]-
> Add `#:property PublishAot=false`. File-based apps default to AOT settings.

> [!question]
> What does `XmlSerializer` need that `System.Text.Json` does not?

> [!answer]-
> A public parameterless constructor. `System.Text.Json` can use a class's only constructor even if it has parameters.

> [!question]
> What is an object graph?

> [!answer]-
> A set of objects linked by references, directly or through a chain.

## Sources

- [How to serialize JSON](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/how-to) (defaults: public properties, fields ignored, names match .NET, minified)
- [Configure JsonSerializerOptions](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/configure-options) (web defaults, `JsonSerializerOptions.Web` .NET 9+, reuse instances)
- [Immutable types](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/immutability) (constructor selection)
- [File-based apps](https://learn.microsoft.com/en-us/dotnet/core/sdk/file-based-apps)
- [Source-generation modes](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/source-generation-modes) (reflection mode vs source-generation mode)
- [Customize property names](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/customize-properties) (naming policy)
- [Object and collection initializers](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/classes-and-structs/object-and-collection-initializers)
- [new operator](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/operators/new-operator) (target-typed `new`)
- [Raw string literals](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/tokens/raw-string)
- [using statement](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/statements/using) and [Implement a DisposeAsync method](https://learn.microsoft.com/en-us/dotnet/standard/garbage-collection/implementing-disposeasync) (`await using` calls `DisposeAsync`)
- Price, M. J. (2025). *C# 14 and .NET 10*, ch. 9: object graph, serialization pp. 494–495; `XmlSerializer`, parameterless constructor, `[XmlAttribute]` pp. 495–501; Json.NET pp. 501–502; `System.Text.Json` pp. 502–504; `JsonSchemaExporter` (.NET 9) pp. 504–505; options and `[JsonInclude]` pp. 507–510.
- All snippets run on .NET 10 (SDK 10.0.115), Linux, with `#:property PublishAot=false`. Without it: the `InvalidOperationException` quoted above.
